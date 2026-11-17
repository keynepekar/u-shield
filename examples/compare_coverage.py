"""Compare two recorded rejection policies at exactly matched test coverage."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from ushield.evaluation.evaluate import (
    check_metrics_file,
    curves_from_predictions,
    evaluate_predictions,
    evaluation_ids,
    load_run,
    partition_by_id,
    truth_by_id,
)
from ushield.evaluation.metrics import selective_metrics

POLICIES = ("margin", "sl_support")
TARGETS = (0.25, 0.50, 0.75, 0.90)
MAX_GAP = 0.05


def compare(directory):
    manifest, split, rows = load_run(directory)
    truths = truth_by_id(split)
    expected = evaluation_ids(split, truths)
    frozen = evaluate_predictions(rows, truths, allowed_ids=expected,
                                  partitions=partition_by_id(split))
    check_metrics_file(directory, frozen)

    baseline = {
        (row["model"], row["evaluation"], row["record_id"]): row["decision"]
        for row in rows if row["policy"] == "no_rejection"
    }
    groups = defaultdict(dict)
    for row in rows:
        model, evaluation, policy = row["model"], row["evaluation"], row["policy"]
        if policy in POLICIES:
            record_id = row["record_id"]
            if row.get("base_decision") != baseline.get((model, evaluation, record_id)):
                raise ValueError("rejection policy must use the same binary verdict as the baseline")
            if row.get("rejection_score") in (None, ""):
                raise ValueError("rejection policy must provide a score for every record")
            groups[(model, evaluation)].setdefault(policy, {})[record_id] = row

    if set(groups) != {(model, evaluation) for model in frozen for evaluation in expected}:
        raise ValueError("missing model or evaluation in rejection comparisons")

    comparisons = []
    for (model, evaluation), policies in sorted(groups.items()):
        if any(set(policies.get(policy, ())) != expected[evaluation] for policy in POLICIES):
            raise ValueError(f"{model}/{evaluation}: incomplete paired policy predictions")
        n = len(expected[evaluation])
        curves = {policy: {} for policy in POLICIES}
        for point in curves_from_predictions(
            [row for records in policies.values() for row in records.values()], truths
        ):
            curves[point["policy"]][point["accepted"]] = point["threshold"]
        common = set(curves["margin"]) & set(curves["sl_support"])

        for target in TARGETS:
            matched = min(common, key=lambda count: (abs(count - target * n), count), default=None)
            result = {"model": model, "evaluation": evaluation, "target": target,
                      "records": n, "matched_coverage": None, "policies": None}
            if matched is not None and abs(matched - target * n) <= MAX_GAP * n:
                result["matched_coverage"] = matched / n
                result["policies"] = {}
                for policy, records in policies.items():
                    cutoff = curves[policy][matched]
                    decisions = [
                        row["base_decision"] if float(row["rejection_score"]) <= cutoff else "ABSTAIN"
                        for row in records.values()
                    ]
                    metrics = selective_metrics([truths[rid] for rid in records], decisions)
                    if metrics["counts"]["accepted"] != matched:
                        raise ValueError("matched coverage differs from the reported operating point")
                    result["policies"][policy] = metrics
            comparisons.append(result)

    return {
        "data_mode": manifest["data_mode"],
        "seed": manifest["seed"],
        "held_out_subtype": split["held_out_subtype"],
        "group_strategy": split["group_strategy"],
        "analysis": "descriptive_test_coverage_only",
        "max_target_gap": MAX_GAP,
        "frozen_policy_metrics": frozen,
        "matched_points": comparisons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    results = [compare(directory) for directory in args.runs]
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(results, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
