"""Replay frozen rejection flags as advisory queues using existing run artifacts."""

import argparse
import csv
import json
from pathlib import Path

from ushield.evaluation.review import review_at_capacity, review_report
from ushield.evaluation.review_artifacts import FLAG_POLICIES, verified_review_cohorts

FLAG_COLUMNS = ("data_mode", "seed", "model", "evaluation", "record_id", "flag_policy", "probability",
                "issued_verdict", "review_flag", "review_if_predicted_benign")


def compare(directory, *, per_record=False, capacity_percentages=()):
    manifest, split, metrics, cohorts = verified_review_cohorts(directory)
    report = []
    capacity_comparisons = []
    for model, evaluation, ids, labels, probabilities, verdicts, decisions, scores in cohorts:
        for policy in FLAG_POLICIES:
            flags = [d == "ABSTAIN" for d in decisions[policy]]
            if per_record:
                report.extend({
                    "data_mode": manifest["data_mode"], "seed": manifest["seed"],
                    "model": model, "evaluation": evaluation, "record_id": rid,
                    "flag_policy": policy, "probability": probability, "issued_verdict": verdict,
                    "review_flag": int(flag), "review_if_predicted_benign": int(flag and verdict == "BENIGN"),
                } for rid, probability, verdict, flag in zip(ids, probabilities, verdicts, flags))
                continue
            report.append({
                "model": model, "evaluation": evaluation, "flag_policy": policy,
                "frozen_threshold": manifest["frozen_policies"][model]["policies"][policy]["threshold"],
                "issued_with_hard_rejection": metrics[model][policy][evaluation],
                "advisory": review_report(labels, verdicts, flags),
            })
        if capacity_percentages:
            capacity_comparisons.append({
                "model": model, "evaluation": evaluation,
                "points": review_at_capacity(labels, verdicts, ids, scores, capacity_percentages),
            })
    if per_record:
        return report
    result = {
        "data_mode": manifest["data_mode"], "git_commit": manifest["git_commit"],
        "seed": manifest["seed"], "split_manifest_sha256": manifest["split_manifest_sha256"],
        "held_out_subtype": split["held_out_subtype"], "group_strategy": split["group_strategy"],
        "support_settings": manifest.get("support_settings", {"method": "exact"}),
        "frozen_policies_sha256": manifest["frozen_policies_sha256"],
        "analysis": "offline_queue_workload_no_review_outcomes",
        "comparisons": report,
    }
    if capacity_percentages:
        result["capacity_comparison"] = {
            "analysis": "retrospective_ranked_benign_queue",
            "tie_break": "ascending SHA-256 of record_id, then record_id",
            "comparisons": capacity_comparisons,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True, help="new report path")
    parser.add_argument("--per-record", action="store_true",
                        help="write a local CSV of binary verdicts and review flags from one run")
    parser.add_argument("--capacity-pct", type=int, action="append", default=[],
                        help="compare ranked BENIGN queues with this percentage of all rows as slots")
    args = parser.parse_args()
    if args.per_record and len(args.runs) != 1:
        parser.error("--per-record requires exactly one run")
    if args.per_record and args.capacity_pct:
        parser.error("--capacity-pct requires the aggregate report")
    try:
        reports = [compare(path, per_record=args.per_record, capacity_percentages=args.capacity_pct)
                   for path in args.runs]
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            if args.per_record:
                writer = csv.DictWriter(stream, fieldnames=FLAG_COLUMNS)
                writer.writeheader()
                writer.writerows(reports[0])
            else:
                json.dump(reports, stream, indent=2, allow_nan=False)
                stream.write("\n")
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
