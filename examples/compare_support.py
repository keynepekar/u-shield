"""Compare support methods only after matching split, baseline scores and decisions."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from ushield.evaluation.evaluate import (
    check_metrics_file,
    evaluate_predictions,
    evaluation_ids,
    load_run,
    partition_by_id,
    truth_by_id,
)
from ushield.evaluation.metrics import rejection_costs
from ushield.evaluation.policies import apply_rejection


def read_run(directory):
    manifest, split, rows = load_run(directory)
    truths = truth_by_id(split)
    expected = evaluation_ids(split, truths)
    results = evaluate_predictions(rows, truths, allowed_ids=expected,
                                   partitions=partition_by_id(split))
    check_metrics_file(directory, results)
    models = manifest["classifier_settings"]
    policies = manifest["policies"]
    frozen = manifest["frozen_policies"]
    digest = hashlib.sha256(json.dumps(frozen, sort_keys=True, allow_nan=False).encode("utf-8"))
    if digest.hexdigest() != manifest["frozen_policies_sha256"] or set(frozen) != set(models):
        raise ValueError("support comparison requires verified frozen model policies")
    if set(results) != set(models):
        raise ValueError("prediction models differ from the run manifest")
    for model in results.values():
        if set(model) != set(policies):
            raise ValueError("prediction policies differ from the run manifest")
        for policy in model.values():
            if set(policy) != set(expected) or any(
                policy[evaluation]["counts"]["total"] != len(ids)
                for evaluation, ids in expected.items()
            ):
                raise ValueError("support comparison requires complete evaluation predictions")

    def key(row):
        return row["model"], row["evaluation"], row["record_id"]

    base = {key(row): (float(row["probability"]), row["decision"])
            for row in rows if row["policy"] == "no_rejection"}
    support_verdicts = {key(row): row["decision"] for row in rows if row["policy"] == "sl_support"}
    support_rows = defaultdict(list)
    for row in rows:
        probability, verdict = base[key(row)]
        if row["base_decision"] != verdict or row["decision"] not in (verdict, "ABSTAIN"):
            raise ValueError("policy changes the frozen binary verdict")
        if float(row["probability"]) != probability or verdict == "ABSTAIN":
            raise ValueError("support comparison requires common binary scores and verdicts")
        if row["policy"] == "sl_support":
            support_rows[row["model"]].append(row)
    for model, scored in support_rows.items():
        decisions = apply_rejection([r["base_decision"] for r in scored],
                                    [r["rejection_score"] for r in scored],
                                    frozen[model]["policies"]["sl_support"]["threshold"])
        if decisions != [r["decision"] for r in scored]:
            raise ValueError(f"{model}: support decisions differ from frozen rejection")
    paired = {name: manifest[name] for name in (
        "split_manifest_sha256", "data_mode", "seed", "python", "sklearn",
        "classifier_settings", "calibrator", "validation_target_coverage", "tie_rule",
    )}
    paired["attack_thresholds"] = {name: manifest["frozen_policies"][name]["attack_threshold"]
                                   for name in models}
    profile = json.loads((directory / "profile.json").read_text(encoding="utf-8"))
    if profile.get("native_thread_limit") != 1 or profile.get("clock") != "process_cpu_seconds":
        raise ValueError("expected a single-thread CPU profile")
    report = {
        "commit": manifest["git_commit"],
        "support": manifest["support_settings"],
        "validation_scale": manifest["support_distance_scale"],
        "validation_coverage": manifest["validation_actual_coverage"],
        "cpu_seconds": {phase: profile[phase]
                        for phase in ("support_fit", "support_validation", "support_test")},
        "metrics": {model: result["sl_support"] for model, result in results.items()},
        "frozen_rejection_costs": {
            model: {evaluation: rejection_costs(metrics, result["no_rejection"][evaluation])
                    for evaluation, metrics in result["sl_support"].items()}
            for model, result in results.items()
        },
    }
    return paired, base, support_verdicts, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exact_run", type=Path)
    parser.add_argument("variant_runs", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True, help="new JSON output path")
    parser.add_argument("--require-identical-verdicts", action="store_true",
                        help="exit nonzero if any sl_support verdict differs from the reference")
    args = parser.parse_args()
    verdicts_differ = False
    try:
        paired, baseline, exact_verdicts, exact = read_run(args.exact_run)
        if exact["support"]["method"] != "exact":
            raise ValueError("the reference run must use exact support")
        reports = [exact]
        for path in args.variant_runs:
            other, scores, verdicts, report = read_run(path)
            if other != paired or scores != baseline:
                raise ValueError(f"{path}: split, model settings or binary predictions differ")
            if report["support"]["method"] not in ("cdist", "minibatch-kmeans", "e-means"):
                raise ValueError(f"{path}: expected a support variant run")
            disagreements = {model: dict.fromkeys(evals, 0)
                             for model, evals in report["metrics"].items()}
            for (model, evaluation, record_id), decision in exact_verdicts.items():
                disagreements[model][evaluation] += decision != verdicts[model, evaluation, record_id]
            report["support_verdict_disagreements_with_exact"] = disagreements
            verdicts_differ |= any(count > 0 for by_eval in disagreements.values()
                                   for count in by_eval.values())
            reports.append(report)
        result = json.dumps({"comparison": paired, "reports": reports}, indent=2, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(result)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        parser.error(str(error))
    if args.require_identical_verdicts and verdicts_differ:
        parser.exit(1, f"sl_support verdicts differ from the exact reference. See {args.output}\n")


if __name__ == "__main__":
    main()
