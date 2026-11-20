"""Reproducible synthetic pipeline smoke test. No network traffic is used."""

import argparse
from pathlib import Path

from ushield.data import build_split, fixture, model_inputs
from ushield.evaluation.run import experiment_options, run_policies, support_from_options


def generate(seed):
    records, schema = fixture(seed)
    splits, manifest = build_split(
        records, feature_schema=schema, held_out_subtype="ddos_beta", seed=seed,
        generator={"name": "ushield.data.fixture", "version": 1, "seed": seed},
    )
    partitions = {}
    manifest["record_metadata"] = {}
    for split, rows in splits.items():
        features, labels = model_inputs(rows)
        partitions[split] = [{"id": r.record_id, "x": x, "y": y, "subtype": r.subtype}
                             for r, x, y in zip(rows, features, labels)]
        for r in rows:
            manifest["record_metadata"][r.record_id] = {
                "label": r.label, "subtype": r.subtype,
                "group_id": r.group_id, "source": r.source,
            }
    return partitions, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="new output directory, which must not already exist")
    parser.add_argument("--seed", type=int, default=42)
    experiment_options(parser)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new directory")
    support = support_from_options(parser, args)

    splits, split_manifest = generate(args.seed)
    _, _, count = run_policies(
        splits, split_manifest, seed=args.seed, output=args.output,
        data_mode="synthetic_smoke_test",
        description="Shared artificial fixture with validated groups and OOD isolation; "
                    "no detection claims.",
        hist_gradient_boosting=args.hist_gradient_boosting, profile=args.profile, support=support,
        support_budget=args.support_budget)
    print(f"SYNTHETIC SMOKE TEST: wrote {count} computed predictions to {args.output}")


if __name__ == "__main__":
    main()
