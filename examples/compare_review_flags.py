"""Replay frozen rejection flags as advisory queues using existing run artifacts."""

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
from ushield.evaluation.policies import apply_rejection, binary_decisions
from ushield.evaluation.review import review_at_capacity, review_report

FLAG_POLICIES = ("margin", "sl_support")
BASELINE = "no_rejection"
FLAG_COLUMNS = ("data_mode", "seed", "model", "evaluation", "record_id", "flag_policy", "probability",
                "issued_verdict", "review_flag", "review_if_predicted_benign")


def compare(directory, *, per_record=False, capacity_percentages=()):
    manifest, split, rows = load_run(directory)
    truths = truth_by_id(split)
    expected = evaluation_ids(split, truths)
    metrics = evaluate_predictions(rows, truths, allowed_ids=expected,
                                   partitions=partition_by_id(split))
    check_metrics_file(directory, metrics)

    frozen = manifest["frozen_policies"]
    fingerprint = hashlib.sha256(json.dumps(frozen, sort_keys=True, allow_nan=False)
                                 .encode("utf-8")).hexdigest()
    if fingerprint != manifest["frozen_policies_sha256"] or set(frozen) != set(metrics):
        raise ValueError("frozen policy digest or model set differs from the manifest")

    groups = defaultdict(dict)
    for row in rows:
        if row["policy"] in (BASELINE, *FLAG_POLICIES):
            groups[row["model"], row["evaluation"], row["policy"]][row["record_id"]] = row

    report = []
    capacity_comparisons = []
    for model, settings in sorted(frozen.items()):
        for evaluation, records in sorted(expected.items()):
            ids = sorted(records)
            baseline = groups[model, evaluation, BASELINE]
            if baseline.keys() != records:
                raise ValueError(f"{model}/{evaluation}: incomplete binary baseline")
            verdicts = [baseline[rid]["decision"] for rid in ids]
            labels = [truths[rid] for rid in ids]
            probabilities = [baseline[rid]["probability"] for rid in ids]
            scores_for_capacity = {}
            if verdicts != binary_decisions(probabilities, settings["attack_threshold"]):
                raise ValueError(f"{model}/{evaluation}: verdicts differ from the frozen attack threshold")
            for policy in FLAG_POLICIES:
                recorded = groups[model, evaluation, policy]
                if recorded.keys() != records:
                    raise ValueError(f"{model}/{evaluation}/{policy}: incomplete rejection predictions")
                if verdicts != [recorded[rid]["base_decision"] for rid in ids]:
                    raise ValueError(f"{model}/{evaluation}/{policy}: unpaired binary verdicts")
                threshold = settings["policies"][policy]["threshold"]
                scores = [recorded[rid]["rejection_score"] for rid in ids]
                decisions = apply_rejection(verdicts, scores, threshold)
                if capacity_percentages:
                    scores_for_capacity[policy] = scores
                if decisions != [recorded[rid]["decision"] for rid in ids]:
                    raise ValueError(f"{model}/{evaluation}/{policy}: decisions differ from frozen rejection")
                flags = [d == "ABSTAIN" for d in decisions]
                if per_record:
                    report.extend({
                        "data_mode": manifest["data_mode"], "seed": manifest["seed"],
                        "model": model, "evaluation": evaluation, "record_id": rid,
                        "flag_policy": policy, "probability": probability, "issued_verdict": verdict,
                        "review_flag": int(flag),
                        "review_if_predicted_benign": int(flag and verdict == "BENIGN"),
                    } for rid, probability, verdict, flag in zip(ids, probabilities, verdicts, flags))
                    continue
                report.append({
                    "model": model, "evaluation": evaluation, "flag_policy": policy,
                    "frozen_threshold": threshold,
                    "issued_with_hard_rejection": metrics[model][policy][evaluation],
                    "advisory": review_report(labels, verdicts, flags),
                })
            if capacity_percentages:
                capacity_comparisons.append({
                    "model": model, "evaluation": evaluation,
                    "points": review_at_capacity(labels, verdicts, ids, scores_for_capacity,
                                                 capacity_percentages),
                })
    if per_record:
        return report
    result = {
        "data_mode": manifest["data_mode"], "git_commit": manifest["git_commit"],
        "seed": manifest["seed"], "split_manifest_sha256": manifest["split_manifest_sha256"],
        "held_out_subtype": split["held_out_subtype"], "group_strategy": split["group_strategy"],
        "support_settings": manifest.get("support_settings", {"method": "exact"}),
        "frozen_policies_sha256": fingerprint,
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
