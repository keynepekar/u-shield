"""Compare calibrated probabilities and SL projections from verified run artifacts."""

import argparse
import csv
import json
import math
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
from ushield.opinion import BinomialOpinion

SCORE_POLICIES = ("no_rejection", "sl_fixed_evidence", "sl_support")
LOG_LOSS_EPSILON = 1e-15


def score_metrics(probabilities, truths):
    """Score every test row before abstention, clipping only for log loss."""
    errors, losses = [], []
    for probability, truth in zip(probabilities, truths, strict=True):
        errors.append((probability - truth) ** 2)
        correct = probability if truth == 1 else 1 - probability
        correct = min(max(correct, LOG_LOSS_EPSILON), 1 - LOG_LOSS_EPSILON)
        losses.append(-math.log(correct))
    return {"brier": math.fsum(errors) / len(errors),
            "log_loss": math.fsum(losses) / len(losses)}


def compare(directory):
    manifest, split, rows = load_run(directory)
    truths = truth_by_id(split)
    expected = evaluation_ids(split, truths)
    results = evaluate_predictions(rows, truths, allowed_ids=expected,
                                   partitions=partition_by_id(split))
    check_metrics_file(directory, results)
    models = manifest["frozen_policies"]
    if not models or set(models) != set(results):
        raise ValueError("prediction models differ from the frozen run manifest")

    scores = defaultdict(dict)
    for row in rows:
        policy = row["policy"]
        if policy not in SCORE_POLICIES:
            continue
        record_id = row["record_id"]
        if row.get("subtype") != split["record_metadata"][record_id]["subtype"]:
            raise ValueError("prediction subtype differs from the split manifest")
        if policy == "no_rejection":
            probability = float(row["probability"])
        else:
            opinion = BinomialOpinion(*(float(row[field]) for field in
                                        ("belief", "disbelief", "uncertainty", "base_rate")))
            probability = float(row["projected_probability"])
            if (not 0 <= probability <= 1 or not math.isclose(
                    probability, opinion.projected_probability(), rel_tol=0, abs_tol=1e-12)):
                raise ValueError("projected probability does not match its opinion")
        scores[row["model"], row["evaluation"], policy][record_id] = probability

    report = []
    for model in sorted(models):
        for evaluation, record_ids in sorted(expected.items()):
            ids = sorted(record_ids)
            labels = [truths[record_id] for record_id in ids]
            for policy in SCORE_POLICIES:
                group = scores[model, evaluation, policy]
                if set(group) != record_ids:
                    raise ValueError(f"{model}/{evaluation}/{policy}: incomplete paired scores")
                report.append({
                    "model": model,
                    "evaluation": evaluation,
                    "score": "calibrated_probability" if policy == "no_rejection" else policy,
                    "records": len(ids),
                    "benign": labels.count(0),
                    "attacks": labels.count(1),
                    **score_metrics([group[record_id] for record_id in ids], labels),
                })
    return {
        "data_mode": manifest["data_mode"],
        "git_commit": manifest["git_commit"],
        "seed": manifest["seed"],
        "held_out_subtype": split["held_out_subtype"],
        "group_strategy": split["group_strategy"],
        "log_loss_epsilon": LOG_LOSS_EPSILON,
        "scores_before_abstention": report,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True, help="new JSON output path")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("--output already exists; choose a new path")
    try:
        reports = [compare(directory) for directory in args.runs]
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(reports, stream, indent=2, allow_nan=False)
            stream.write("\n")
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
