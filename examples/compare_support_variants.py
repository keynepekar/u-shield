"""Test regularized Mahalanobis support and verdict-based rejection on synthetic shifts."""

import argparse
import json
import platform
from pathlib import Path
from time import process_time

import numpy as np
import scipy
import sklearn
from scipy.spatial.distance import cdist
from sklearn.covariance import LedoitWolf
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from ushield.evaluation.baselines import MODELS, attack_probabilities, fit_calibrated
from ushield.evaluation.metrics import rejection_costs, selective_metrics
from ushield.evaluation.policies import (
    apply_rejection,
    binary_decisions,
    fit_rejection_threshold,
    margin_rejection_scores,
    select_attack_threshold,
)
from ushield.evaluation.review import review_at_capacity, review_report
from ushield.support import NeighborSupport

TARGET = 0.90
VERDICT_TARGETS = {"BENIGN": 0.85, "ATTACK": 0.95}
REVIEW_CAPACITIES = (5, 10, 20)
KNOWN = ("common_benign", "common_attack", "rare_benign")


def synthetic_groups(seed):
    rng = np.random.default_rng(seed)
    centers = {name: np.zeros(39) for name in (*KNOWN, "remote_attack", "overlap_attack")}
    centers["common_attack"][:7] = 1.15
    centers["rare_benign"][21:28] = 2.2
    centers["remote_attack"][:7] = 1.15
    centers["remote_attack"][28:36] = 2.5
    centers["overlap_attack"][28:36] = 2.5
    attacks = {"common_attack", "remote_attack", "overlap_attack"}

    def draw(*groups):
        rows, labels, names = [], [], []
        for name, size in groups:
            correlated = rng.normal(0, 0.45, size=(size, 3)).repeat(13, axis=1)
            rows.append(centers[name] + correlated + rng.normal(0, 0.25, size=(size, 39)))
            labels.extend([int(name in attacks)] * size)
            names.extend([name] * size)
        return np.concatenate(rows), np.asarray(labels), np.asarray(names)

    return draw


class MahalanobisSupport:
    """Closest binary class center with pooled, regularized within-class covariance."""

    def fit(self, features, labels):
        labels = np.asarray(labels)
        if labels.ndim != 1 or labels.dtype.kind not in "iu" or (
            len(labels) != len(features) or set(labels) != {0, 1}
        ):
            raise ValueError("training needs both binary classes")
        self.scaler = StandardScaler().fit(features)
        standardized = self.scaler.transform(features)
        self.centers = np.asarray([standardized[labels == label].mean(axis=0) for label in (0, 1)])
        self.covariance = LedoitWolf(assume_centered=True).fit(standardized - self.centers[labels])
        return self

    def distances(self, features):
        distances = cdist(self.scaler.transform(features), self.centers, metric="mahalanobis",
                          VI=self.covariance.precision_).min(axis=1)
        if not np.isfinite(distances).all():
            raise ValueError("Mahalanobis distances must be finite")
        return distances


def fit_by_verdict(scores, decisions):
    if len(scores) != len(decisions) or set(decisions) != set(VERDICT_TARGETS):
        raise ValueError("validation requires one score per decision and both predicted verdicts")
    return {verdict: fit_rejection_threshold(
                [score for score, decision in zip(scores, decisions) if verdict == decision], target)
            for verdict, target in VERDICT_TARGETS.items()}


def apply_by_verdict(scores, decisions, frozen):
    if not np.isfinite(scores).all() or set(decisions) - frozen.keys():
        raise ValueError("rejection requires finite scores and a frozen threshold per verdict")
    return ["ABSTAIN" if score > frozen[decision]["threshold"] else decision
            for score, decision in zip(scores, decisions, strict=True)]


@threadpool_limits.wrap(limits=1)
def compare(seed):
    draw = synthetic_groups(seed)
    train_x, train_y, _ = draw(*zip(KNOWN, (800, 800, 12)))
    cal_x, cal_y, _ = draw(*zip(KNOWN, (350, 350, 6)))
    val_x, val_y, _ = draw(*zip(KNOWN, (300, 300, 8)))

    start = process_time()
    exact = NeighborSupport().fit(train_x)
    exact_fit = process_time() - start
    start = process_time()
    mahalanobis = MahalanobisSupport().fit(train_x, train_y)
    maha_fit = process_time() - start
    val_exact, val_maha = exact.distances(val_x), mahalanobis.distances(val_x)
    fitted = {}
    for name in MODELS:
        model = fit_calibrated(name, train_x, train_y, cal_x, cal_y, seed=seed)
        probabilities = attack_probabilities(model, val_x)
        attack = select_attack_threshold(probabilities, [int(y) for y in val_y])["attack_threshold"]
        by_verdict = fit_by_verdict(val_exact, binary_decisions(probabilities, attack))
        achieved = sum(group["accepted"] for group in by_verdict.values()) / len(val_y)
        frozen = {
            "margin": fit_rejection_threshold(margin_rejection_scores(probabilities, attack), TARGET),
            "exact": fit_rejection_threshold(val_exact, TARGET),
            "mahalanobis": fit_rejection_threshold(val_maha, TARGET),
            "exact_matched_validation": fit_rejection_threshold(val_exact, achieved),
            "exact_by_verdict": by_verdict,
        }
        fitted[name] = (model, attack, frozen)

    # Create test fixtures only after fitting the support, base models and all thresholds.
    id_x, id_y, id_groups = draw(*zip(KNOWN, (400, 400, 20)))
    id_keys = [f"test-{i}" for i in range(len(id_y))]
    benign_keys = [key for key, label in zip(id_keys, id_y) if label == 0]
    evals = {"id": (id_x, id_y, id_groups, id_keys)}
    next_id = len(id_y)
    for scenario in ("remote_attack", "overlap_attack"):
        novel_x, novel_y, novel_groups = draw((scenario, 400))
        novel_keys = [f"test-{i}" for i in range(next_id, next_id + len(novel_y))]
        next_id += len(novel_y)
        evals[scenario] = (np.concatenate((id_x[id_y == 0], novel_x)),
                           np.concatenate((id_y[id_y == 0], novel_y)),
                           np.concatenate((id_groups[id_y == 0], novel_groups)),
                           benign_keys + novel_keys)

    timings = {"exact_fit": exact_fit, "mahalanobis_fit": maha_fit, "test": {}}
    model_results = {name: {"attack_threshold": attack, "frozen_on_validation": frozen,
                            "evaluation": {}, "review_capacity": {}}
                     for name, (_, attack, frozen) in fitted.items()}
    for partition, (features, truth, groups, record_ids) in evals.items():
        labels = [int(y) for y in truth]
        start = process_time()
        exact_scores = exact.distances(features)
        exact_time = process_time() - start
        start = process_time()
        maha_scores = mahalanobis.distances(features)
        timings["test"][partition] = {"exact": exact_time, "mahalanobis": process_time() - start}
        for name, (model, attack, frozen) in fitted.items():
            probabilities = attack_probabilities(model, features)
            base = binary_decisions(probabilities, attack)
            baseline = selective_metrics(labels, base)
            scored = {"margin": margin_rejection_scores(probabilities, attack),
                      "exact": exact_scores, "mahalanobis": maha_scores,
                      "exact_matched_validation": exact_scores}
            model_results[name]["review_capacity"][partition] = review_at_capacity(
                labels, base, record_ids, {"margin": scored["margin"], "exact": exact_scores},
                REVIEW_CAPACITIES,
            )
            verdicts = {"no_rejection": base}
            for policy, scores in scored.items():
                verdicts[policy] = apply_rejection(base, scores, frozen[policy]["threshold"])
            verdicts["exact_by_verdict"] = apply_by_verdict(exact_scores, base, frozen["exact_by_verdict"])
            results = {}
            for policy, decisions in verdicts.items():
                metrics = selective_metrics(labels, decisions)
                rare = [decision for group, decision in zip(groups, decisions) if group == "rare_benign"]
                results[policy] = {"metrics": metrics,
                                   "rejection_costs": rejection_costs(metrics, baseline),
                                   "rare_benign": {"records": len(rare),
                                                   "abstentions": rare.count("ABSTAIN")}}
                if policy in ("margin", "exact", "exact_by_verdict"):
                    results[policy]["advisory_review"] = review_report(
                        labels, base, [decision == "ABSTAIN" for decision in decisions]
                    )
            model_results[name]["evaluation"][partition] = results
    return {"seed": seed, "features": train_x.shape[1], "train_rows": len(train_x),
            "validation_rows": len(val_x), "models": model_results,
            "mahalanobis_shrinkage": mahalanobis.covariance.shrinkage_,
            "support_cpu_seconds": timings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new path")
    report = {"data_mode": "synthetic_smoke_test", "native_thread_limit": 1,
              "python": platform.python_version(), "sklearn": sklearn.__version__,
              "scipy": scipy.__version__,
              "global_validation_target": TARGET, "validation_targets_by_verdict": VERDICT_TARGETS,
              "review_capacity_percentages": REVIEW_CAPACITIES,
              "results": [compare(seed) for seed in (42, 43, 44)]}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
