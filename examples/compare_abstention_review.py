"""Compare review of withheld verdicts offline using verified run artifacts."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from ushield.data.audit import ARCHIVE_SHA256
from ushield.evaluation.review import review_abstentions_at_capacity
from ushield.evaluation.review_artifacts import verified_review_cohorts
from ushield.replay import _manifest, _split_manifest


def verify_expanded_icmp_syn(runs):
    """Check the six published-pilot cells before reading any predictions."""
    expected = {(target, seed) for target in ("ICMP", "SYN") for seed in (42, 43, 44)}
    if len(runs) != len(expected):
        raise ValueError("expected six runs for ICMP and SYN, seeds 42–44")
    seen = set()
    source_reference = None
    for path in runs:
        manifest = _manifest(path)
        if (manifest.get("data_mode") != "measured_public_dataset"
                or manifest.get("dataset") != "CICIoT2023"
                or manifest.get("archive_sha256") != ARCHIVE_SHA256
                or "paired_arm" in manifest):
            raise ValueError(f"{path}: expected an ordinary CICIoT2023 held-out pilot")
        split = _split_manifest(path, manifest)
        if split is None or split.get("group_strategy") != "exploratory_file_disjoint":
            raise ValueError(f"{path}: expected a linked file-disjoint split")
        cell = (split.get("held_out_subtype"), split["seed"])
        if cell not in expected or cell in seen:
            raise ValueError(f"{path}: unexpected or duplicate held-out subtype/seed {cell}")
        seen.add(cell)

        sampling = split.get("sampling")
        if (not isinstance(sampling, dict) or sampling.get("per_file") != 1000
                or sampling.get("seed") != split["seed"]):
            raise ValueError(f"{path}: expected 1000 sampled rows per file with the run seed")
        sources = split["sources"]
        if Counter(s["subtype"] for s in sources) != {"benign": 4, "ICMP": 27, "SYN": 16, "UDP": 21}:
            raise ValueError(f"{path}: expected the expanded 68-file pilot selection")
        hashes = {s["path"]: s["sha256"] for s in sources}
        if len(hashes) != 68 or any(not digest for digest in hashes.values()):
            raise ValueError(f"{path}: expected unique source paths with recorded digests")
        if source_reference is None:
            source_reference = hashes
        elif hashes != source_reference:
            raise ValueError(f"{path}: source paths or digests differ across the batch")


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
    parser.add_argument("--require-expanded-icmp-syn", action="store_true",
                        help="verify the six expanded file-disjoint ICMP/SYN runs, seeds 42–44")
    args = parser.parse_args()
    try:
        if args.require_expanded_icmp_syn:
            verify_expanded_icmp_syn(args.runs)
        reports = [compare(directory, args.slots) for directory in args.runs]
        result = json.dumps(reports, indent=2, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(result)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
