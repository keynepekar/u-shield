"""Export counts and a UDP opinion from the two verified public replay runs."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

from ushield.evaluation.evaluate import (
    check_metrics_file, evaluate_predictions, evaluation_ids, load_run,
    partition_by_id, truth_by_id,
)

GROUPS = (("id", "benign"), ("id", "SYN"), ("ood", "ICMP"))
VERDICTS = ("BENIGN", "ATTACK", "ABSTAIN")
POLICIES = ("no_rejection", "margin", "sl_support")
SIZES = (25, 100, 250, 500, 1000, None)
MIXES = {
    "balanced": (100, 100, 100),
    "mostly-benign": (1000, 100, 25),
    "all": (None, None, None),
}


def verified(directory, held_out, sources, per_file):
    manifest, split, rows = load_run(directory)
    if (manifest["data_mode"], manifest["dataset"], manifest["seed"],
        split["held_out_subtype"], split["group_strategy"], len(split["sources"]),
        split["sampling"]["per_file"]) != (
            "measured_public_dataset", "CICIoT2023", 42, held_out,
            "exploratory_file_disjoint", sources, per_file,
    ):
        raise ValueError(f"expected the {sources}-file CICIoT2023 {held_out} run at seed 42")
    truths = truth_by_id(split)
    ids = evaluation_ids(split, truths)
    metrics = evaluate_predictions(rows, truths, allowed_ids=ids, partitions=partition_by_id(split))
    check_metrics_file(directory, metrics)
    forest = metrics["random_forest"]
    if any(forest[policy][evaluation]["counts"]["total"] != len(population)
           for policy in POLICIES for evaluation, population in ids.items()):
        raise ValueError("missing random forest predictions")
    provenance = {
        "manifest_sha256": sha256((directory / "manifest.json").read_bytes()).hexdigest(),
        "metrics_sha256": sha256((directory / "metrics.json").read_bytes()).hexdigest(),
        "source_files": sources,
        "sampled_records": sum(source["rows_sampled"] for source in split["sources"]),
    }
    return provenance, forest, rows


def count(values):
    counts = Counter(values)
    return [counts[verdict] for verdict in VERDICTS]


def sample_rank(row):
    return sha256(f"replay-42:{row['record_id']}".encode()).digest()


def icmp_view(directory):
    provenance, _, rows = verified(directory, "ICMP", 16, 1000)
    baseline = {
        (row["evaluation"], row["record_id"]): row["decision"]
        for row in rows if row["model"] == "random_forest" and row["policy"] == "no_rejection"
    }
    groups = {key: [] for key in GROUPS}
    for row in rows:
        key = (row["evaluation"], row["subtype"])
        if row["model"] == "random_forest" and row["policy"] == "sl_support" and key in groups:
            groups[key].append(row)

    seen_ids = set()
    for group in groups.values():
        ids = {r["record_id"] for r in group}
        if not group or len(ids) != len(group) or seen_ids.intersection(ids):
            raise ValueError("expected nonempty, disjoint replay groups")
        seen_ids.update(ids)
        group.sort(key=sample_rank)

    def explore(group, size):
        sample = group[:size]
        uncertainties = [float(row["uncertainty"]) for row in sample]
        if not all(math.isfinite(u) and 0 <= u <= 1 for u in uncertainties):
            raise ValueError("invalid uncertainty in replay sample")
        bins = Counter(min(3, int(u * 4)) for u in uncertainties)
        return {"n": len(sample), "available": len(group),
                "verdicts": count(row["decision"] for row in sample),
                "uncertainty": [bins[i] for i in range(4)]}

    def mixed(group, size):
        sample = group[:size]
        return {"n": len(sample), "sl_support": count(row["decision"] for row in sample),
                "no_rejection": count(baseline[row["evaluation"], row["record_id"]] for row in sample)}

    return {
        **provenance,
        "explore": {str(size) if size is not None else "all":
                    [explore(group, size) for group in groups.values()] for size in SIZES},
        "mix": {key: [mixed(group, size) for group, size in zip(groups.values(), sizes)]
                for key, sizes in MIXES.items()},
    }


def udp_view(directory):
    provenance, forest, rows = verified(directory, "UDP", 68, 2000)
    example = min((row for row in rows
                   if (row["model"], row["policy"], row["evaluation"], row["subtype"])
                   == ("random_forest", "sl_support", "ood", "UDP")),
                  key=sample_rank)
    fields = ("probability", "belief", "disbelief", "uncertainty", "base_rate",
              "projected_probability")
    opinion = {field: float(example[field]) for field in fields}
    counts = forest["no_rejection"]["ood"]["counts"]
    return {
        **provenance, "test_records": counts["total"], "udp_records": counts["attacks"],
        "example": {**opinion, "decision": example["decision"]},
        "benign_records": counts["benign"],
        "policies": {
            policy: {
                "alerts": forest[policy]["ood"]["counts"]["detected_attacks"],
                "benign_abstentions": forest[policy]["ood"]["counts"]["benign_abstentions"],
                "coverage": forest[policy]["ood"]["rates"]["coverage"],
            } for policy in POLICIES
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--icmp-run", type=Path, required=True)
    parser.add_argument("--udp-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = {"data_mode": "measured_public_dataset", "icmp": icmp_view(args.icmp_run),
            "udp": udp_view(args.udp_run)}
    args.output.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
