"""One run: fit, freeze on validation, score test, export the artifact directory.

Shared by the synthetic smoke test and the public pilot so that both use the
same fitting order, policies, exports and evaluator. Requires the ``smoke``
extra (scikit-learn).
"""

import csv
import hashlib
import json
import math
import platform
import subprocess
from pathlib import Path
from time import process_time

import sklearn
from threadpoolctl import threadpool_limits

from ushield.opinion import opinion_from_probability
from ushield.support import NeighborSupport

from .baselines import HISTOGRAM_MODEL, MODELS, attack_probabilities, baseline_settings, fit_calibrated
from .evaluate import (evaluate_predictions, evaluation_ids, metrics_document, partition_by_id,
                       truth_by_id)
from .policies import (ATTACK_THRESHOLD_RULE, POLICIES, TIE_RULE, apply_rejection,
                       binary_decisions, fit_rejection_threshold, margin_rejection_scores,
                       fit_support_budget, select_attack_threshold, sl_uncertainty_log_odds)

# Laboratory settings declared before any test row is scored.
EVIDENCE_MAX = 10.0
PRIOR_WEIGHT = 2.0
BASE_RATE = 0.5
TARGET_COVERAGE = 0.90
SUPPORT_NEIGHBORS = 5
# Scale at the validation quantile matching the coverage target: rows at the
# support-policy acceptance boundary get support exp(-1). The median let flood
# repetition shrink the scale until most benign opinions were vacuous.
SUPPORT_SCALE_QUANTILE = TARGET_COVERAGE
BUDGET_POLICY = "sl_support_budget"
OPINION_POLICIES = ("sl_fixed_evidence", "sl_support", BUDGET_POLICY)
SUPPORT_POLICIES = ("sl_support", "support_distance", BUDGET_POLICY)


def evidence(policy, supports):
    return [EVIDENCE_MAX * (s if policy in ("sl_support", BUDGET_POLICY) else 1.0) for s in supports]


def rejection_scores(policy, probabilities, attack_threshold, distances, distance_scale):
    """Larger scores are withheld first. All policies share one binary decision.

    SL policies rank on the log-odds of u, with log N computed from the distance
    so that a vanishing support never rounds to the same score.
    """
    if policy == "margin":
        return margin_rejection_scores(probabilities, attack_threshold)
    if policy == "sl_fixed_evidence":
        return sl_uncertainty_log_odds([math.log(EVIDENCE_MAX)] * len(probabilities),
                                       prior_weight=PRIOR_WEIGHT)
    if policy in ("sl_support", BUDGET_POLICY):
        return sl_uncertainty_log_odds([math.log(EVIDENCE_MAX) - d / distance_scale
                                        for d in distances], prior_weight=PRIOR_WEIGHT)
    if policy == "support_distance":
        return list(distances)
    raise ValueError(f"policy {policy!r} has no rejection score")


def _git(*arguments):
    try:
        return subprocess.check_output(["git", *arguments], text=True,
                                       cwd=Path(__file__).resolve().parents[3],
                                       stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _budget_percentage(value):
    from argparse import ArgumentTypeError

    pct = int(value)
    if not 0 <= pct <= 100:
        raise ArgumentTypeError("support budget percentage must be in [0, 100]")
    return pct


def experiment_options(parser):
    parser.add_argument("--support-budget", nargs=2, type=_budget_percentage,
                        metavar=("ALERT_PCT", "BENIGN_PCT"),
                        help="add a policy with validation caps on withheld correct alerts and benign rows")
    parser.add_argument("--hist-gradient-boosting", action="store_true",
                        help="add a fixed CPU histogram gradient boosting baseline")
    parser.add_argument("--profile", action="store_true",
                        help="write single-thread process CPU times to profile.json")
    parser.add_argument("--support", choices=("exact", "cdist", "minibatch-kmeans", "e-means"),
                        default="exact", help="choose the train-only support reference")
    parser.add_argument("--prototypes", type=int, help="centroid count for prototype support")
    parser.add_argument("--em-disable-revival", action="store_true",
                        help="disable the e-means small-cluster revival rule")


def support_from_options(parser, args):
    if args.support in ("exact", "cdist"):
        if args.prototypes is not None or args.em_disable_revival:
            parser.error("prototype settings require minibatch-kmeans or e-means support")
        if args.support == "cdist":
            from ushield.compiled_support import CdistSupport

            return CdistSupport(neighbors=SUPPORT_NEIGHBORS)
        return None
    from ushield.prototypes import PrototypeSupport

    if args.prototypes is None:
        parser.error("--prototypes is required for prototype support")
    try:
        return PrototypeSupport(method=args.support, prototypes=args.prototypes, seed=args.seed,
                                em_disable_revival=args.em_disable_revival)
    except ValueError as error:
        parser.error(str(error))


@threadpool_limits.wrap(limits=1)
def run_policies(splits, split_manifest, *, seed, output, data_mode, description,
                 extra_manifest=None, log=None, hist_gradient_boosting=False, profile=False,
                 support=None, support_budget=None):
    """Write split_manifest, manifest, predictions and metrics to a new ``output``.

    ``splits`` maps the five partitions to rows ``{"id", "x", "y", "subtype"}``.
    Only ``x`` enters models and the support reference; ``y`` is used for
    fitting on train/calibration and for validation thresholds only.
    """
    output = Path(output)
    if output.exists():
        raise FileExistsError("output already exists; choose a new directory")
    git_commit = _git("rev-parse", "HEAD")
    if not git_commit:
        raise ValueError("run generation requires a Git checkout with a commit. Clone the repository before running an experiment.")
    log = log or (lambda message: None)
    policy_names = POLICIES if support_budget is None else (*POLICIES, BUDGET_POLICY)
    model_names = (*MODELS, HISTOGRAM_MODEL) if hist_gradient_boosting else MODELS
    timings = {"clock": "process_cpu_seconds", "native_thread_limit": 1, "models": {}}
    xs = {name: [r["x"] for r in rows] for name, rows in splits.items()}
    ys = {name: [r["y"] for r in rows] for name, rows in splits.items()}

    # Fit on train, calibrate on calibration, freeze every threshold on validation.
    start = process_time()
    if support is None:
        support = NeighborSupport(neighbors=SUPPORT_NEIGHBORS)
    support.fit(xs["train"])
    support_settings = getattr(support, "settings", {"method": "exact"})
    timings["support_fit"] = process_time() - start
    start = process_time()
    validation_distances = support.distances(xs["validation"])
    support.calibrate_scale_from_distances(validation_distances, quantile=SUPPORT_SCALE_QUANTILE)
    timings["support_validation"] = process_time() - start

    def support_features(rows):
        distances = support.distances(rows)
        return distances, [math.exp(-d / support.distance_scale) for d in distances]

    log(f"support fitted on {len(xs['train'])} train rows; scale {support.distance_scale:.6g}")
    models, frozen = {}, {}
    for name in model_names:
        start = process_time()
        models[name] = fit_calibrated(name, xs["train"], ys["train"], xs["calibration"],
                                      ys["calibration"], seed=seed)
        timings["models"][name] = {"fit_and_calibration": process_time() - start}
        start = process_time()
        probabilities = attack_probabilities(models[name], xs["validation"])
        operating = select_attack_threshold(probabilities, ys["validation"])
        threshold = operating["attack_threshold"]
        policies = {"no_rejection": {"threshold": None, "actual_coverage": 1.0}}
        for policy in POLICIES[1:]:
            policies[policy] = fit_rejection_threshold(
                rejection_scores(policy, probabilities, threshold, validation_distances,
                                 support.distance_scale), TARGET_COVERAGE)
        if support_budget is not None:
            alert_pct, benign_pct = support_budget
            policies[BUDGET_POLICY] = fit_support_budget(
                rejection_scores(BUDGET_POLICY, probabilities, threshold, validation_distances,
                                 support.distance_scale),
                ys["validation"], binary_decisions(probabilities, threshold),
                alert_pct=alert_pct, benign_pct=benign_pct)
        frozen[name] = {"attack_threshold": threshold, "operating_point": operating,
                        "policies": policies}
        timings["models"][name]["validation"] = process_time() - start
        log(f"{name}: fitted, calibrated and frozen on validation")
    frozen_bytes = json.dumps(frozen, sort_keys=True, allow_nan=False).encode("utf-8")

    # Score test rows only after the configuration above is frozen.
    partition_of = {row["id"]: name for name, rows in splits.items() for row in rows}
    benign_indices = [i for i, label in enumerate(ys["id_test"]) if label == 0]
    benign_test = [splits["id_test"][i] for i in benign_indices]
    evaluations = {"id": splits["id_test"], "ood": benign_test + splits["ood_attack"]}
    start = process_time()
    id_distances, id_supports = support_features(xs["id_test"])
    ood_distances, ood_supports = support_features(xs["ood_attack"])
    support_by_evaluation = {
        "id": (id_distances, id_supports),
        "ood": ([id_distances[i] for i in benign_indices] + ood_distances,
                [id_supports[i] for i in benign_indices] + ood_supports),
    }
    timings["support_test"] = process_time() - start
    predictions = []
    equivalent = True
    for name, model in models.items():
        threshold = frozen[name]["attack_threshold"]
        model_test_time = 0.0
        for split, rows in evaluations.items():
            start = process_time()
            probabilities = attack_probabilities(model, [r["x"] for r in rows])
            model_test_time += process_time() - start
            distances, supports = support_by_evaluation[split]
            base = binary_decisions(probabilities, threshold)
            support_decisions = {}
            for policy in policy_names:
                if policy == "no_rejection":
                    scores, decisions = [None] * len(rows), base
                else:
                    scores = rejection_scores(policy, probabilities, threshold, distances,
                                              support.distance_scale)
                    decisions = apply_rejection(base, scores,
                                                frozen[name]["policies"][policy]["threshold"])
                if policy in ("sl_support", "support_distance"):
                    support_decisions[policy] = decisions
                weights = evidence(policy, supports) if policy in OPINION_POLICIES else None
                for i, row in enumerate(rows):
                    record = {
                        "model": name, "policy": policy, "evaluation": split,
                        "record_id": row["id"], "split": partition_of[row["id"]],
                        "truth": row["y"], "subtype": row["subtype"],
                        "probability": probabilities[i], "attack_threshold": threshold,
                        "base_decision": base[i], "rejection_score": scores[i],
                        "support": supports[i] if policy in SUPPORT_POLICIES else None,
                        "distance": distances[i] if policy in SUPPORT_POLICIES else None,
                        "belief": None, "disbelief": None, "uncertainty": None,
                        "base_rate": None, "projected_probability": None,
                        "decision": decisions[i],
                    }
                    if weights is not None:
                        opinion = opinion_from_probability(probabilities[i], weights[i],
                                                           prior_weight=PRIOR_WEIGHT,
                                                           base_rate=BASE_RATE)
                        record.update(belief=opinion.belief, disbelief=opinion.disbelief,
                                      uncertainty=opinion.uncertainty,
                                      base_rate=opinion.base_rate,
                                      projected_probability=opinion.projected_probability())
                    predictions.append(record)
            equivalent = equivalent and support_decisions["sl_support"] == support_decisions["support_distance"]
        timings["models"][name]["test_probabilities"] = model_test_time

    truths = truth_by_id(split_manifest)
    results = evaluate_predictions(predictions, truths,
                                   allowed_ids=evaluation_ids(split_manifest, truths),
                                   partitions=partition_by_id(split_manifest))

    split_bytes = (json.dumps(split_manifest, indent=2, allow_nan=False) + "\n").encode("utf-8")
    sl_support = frozen[MODELS[0]]["policies"]["sl_support"]
    settings = baseline_settings(seed)
    manifest = {
        "schema_version": 1, "data_mode": data_mode, "description": description,
        "seed": seed, "python": platform.python_version(), "sklearn": sklearn.__version__,
        "git_commit": git_commit,
        "git_status_porcelain": _git("status", "--porcelain"),
        "support_neighbors": support.neighbors,
        "support_settings": support_settings,
        "support_distance_scale": support.distance_scale,
        "support_scale_rule": (
            f"validation distance quantile {SUPPORT_SCALE_QUANTILE} (nearest rank)"),
        "evidence_max": EVIDENCE_MAX, "prior_weight": PRIOR_WEIGHT, "base_rate": BASE_RATE,
        "policies": list(policy_names),
        "attack_threshold_rule": ATTACK_THRESHOLD_RULE,
        "validation_target_coverage": TARGET_COVERAGE,
        # Support uncertainty is model-independent; kept for earlier readers.
        "validation_uncertainty_threshold": sl_support["threshold"],
        "validation_actual_coverage": sl_support["actual_coverage"],
        "tie_rule": TIE_RULE,
        "rejection_score_note": "SL policies rank on log(u / (1 - u)) = log(W) - log(N), with "
                                "log N = log(evidence_max) - distance / scale for support; "
                                "exported opinion masses come from opinion_from_probability",
        "frozen_policies": frozen,
        "equivalence_check": {"sl_support_matches_support_distance": equivalent,
                              "expected": True, "reason": "u is monotone in distance under "
                              "the fixed scale and evidence cap"},
        "frozen_policies_sha256": hashlib.sha256(frozen_bytes).hexdigest(),
        "feature_schema": split_manifest["feature_schema"],
        "split_manifest_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "classifier_settings": {name: settings[name] for name in model_names},
        "calibrator": settings["calibrator"],
        "fit_partition": "train", "support_reference_partition": "train",
        "support_scale_partition": "validation", "threshold_partition": "validation",
        "ood_benign_reference": "reuses benign records from id_test",
        "split_ids": {name: [row["id"] for row in rows] for name, rows in splits.items()},
        **(extra_manifest or {}),
    }
    output.mkdir(parents=True)
    (output / "split_manifest.json").write_bytes(split_bytes)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n",
                                          encoding="utf-8")
    (output / "metrics.json").write_text(
        json.dumps(metrics_document(manifest, results), indent=2, allow_nan=False) + "\n",
        encoding="utf-8")
    with (output / "predictions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=predictions[0].keys())
        writer.writeheader()
        writer.writerows(predictions)
    if profile:
        (output / "profile.json").write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
    return manifest, results, len(predictions)
