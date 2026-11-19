"""Compare review of withheld verdicts offline using verified run artifacts."""

import argparse
import csv
import json
from pathlib import Path

from ushield.evaluation.review import review_abstentions_at_capacity
from ushield.evaluation.review_artifacts import verified_review_cohorts


def compare(directory, slots):
    manifest, split, _, cohorts = verified_review_cohorts(directory)
    return {
        "analysis": "retrospective_abstention_review_workload",
        "data_mode": manifest["data_mode"],
        "git_commit": manifest["git_commit"],
        "seed": manifest["seed"],
        "held_out_subtype": split["held_out_subtype"],
        "group_strategy": split["group_strategy"],
        "split_manifest_sha256": manifest["split_manifest_sha256"],
        "frozen_policies_sha256": manifest["frozen_policies_sha256"],
        "ranking": "descending calibrated attack probability, then SHA-256 of record ID, then ID",
        "comparisons": [
            {"model": model, "evaluation": evaluation,
             **review_abstentions_at_capacity(labels, binary, ids, probabilities, decisions, slots)}
            for model, evaluation, ids, labels, probabilities, binary, decisions, _ in cohorts
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--slots", type=int, action="append", required=True,
                        help="maximum review slots per policy and test, repeatable")
    parser.add_argument("--output", type=Path, required=True, help="new aggregate JSON report")
    args = parser.parse_args()
    try:
        reports = [compare(directory, args.slots) for directory in args.runs]
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(reports, stream, indent=2, allow_nan=False)
            stream.write("\n")
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
