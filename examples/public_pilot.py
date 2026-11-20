"""Exploratory CICIoT2023 pilot on a bounded, deterministic sample. Offline, CPU only.

Reads checksummed pilot CSVs prepared by ``ushield.data prepare-pilot``,
checks that each candidate folder label matches its flood protocol, builds an
exploratory record-level split (identical feature vectors grouped, one DDoS
subtype held out) and runs the shared policy evaluation. Results are labelled
``measured_public_dataset`` with explicit limitations: folder-derived labels,
no verified capture groups, possible residual dependence between partitions.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from ushield.data import build_split, model_inputs, sample_csv
from ushield.data.audit import SIGNATURE, label_consistency, resolve_source_path
from ushield.evaluation.run import experiment_options, run_policies, support_from_options

ARCHIVE_SHA256 = "e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd"
README_SHA256 = "76d79460e416b88a28e9db3573255ea5fb5fca836fc2e3d3f794a4df2b9e7e98"
SPLITS = {"feature-hash": "exploratory_feature_hash", "file-disjoint": "exploratory_file_disjoint"}
SPLIT_LIMITATION = {
    "exploratory_feature_hash":
        "Exploratory record-level split: identical feature vectors are grouped, but rows from "
        "the same capture can fall in different partitions (possible residual dependence).",
    "exploratory_file_disjoint":
        "Exploratory file-disjoint split: each known CSV stays whole in one partition and "
        "vectors shared by two known files are excluded; numbered files are not verified to "
        "be independent captures.",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-root", type=Path, default=Path("data/raw"))
    parser.add_argument("--sources", type=Path, default=Path("data/raw/pilot_sources_observed.json"))
    parser.add_argument("--held-out", choices=sorted(SIGNATURE), required=True)
    parser.add_argument("--per-file", type=int, default=1000, help="rows sampled from each CSV")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--split", choices=sorted(SPLITS), default="feature-hash")
    parser.add_argument("--output", type=Path, required=True)
    experiment_options(parser)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new directory")
    support = support_from_options(parser, args)

    observed = json.loads(args.sources.read_text(encoding="utf-8"))
    if observed.get("archive_sha256") != ARCHIVE_SHA256:
        parser.error("source manifest does not come from the expected CSV.zip")
    records, metadata, schema = [], [], None
    for source in observed["sources"]:
        path = resolve_source_path(args.raw_root, source["path"])
        rows, meta = sample_csv(path, source=source["path"],
                                label=source["label"], subtype=source["subtype"],
                                size=args.per_file, seed=args.seed,
                                expected_schema=schema, expected_sha256=source["sha256"])
        schema = schema or meta["feature_schema"]
        records.extend(rows)
        metadata.append(meta)
        print(f"sampled {meta['rows_sampled']}/{meta['rows_total']} rows from {source['path']}",
              flush=True)

    by_subtype = {}
    for record in records:
        by_subtype.setdefault(record.subtype, []).append(record)
    consistency = label_consistency(by_subtype, schema)
    evidence = (f"Parent folder of official CSV.zip (SHA-256 {ARCHIVE_SHA256}), consistent with the "
                "UNB taxonomy listing ICMP, SYN and UDP floods under DDoS. README_CSV.pdf "
                f"(SHA-256 {README_SHA256}) describes a merged labelled layout and does not "
                "document these folders. Sampled rows passed the protocol consistency check "
                "recorded in the run manifest. Not an official per-row label.")
    sources = [{**{k: m[k] for k in ("path", "sha256", "size_bytes", "label", "subtype")},
                "rows_total": m["rows_total"], "rows_sampled": m["rows_sampled"],
                "label_verified": True, "label_evidence": evidence,
                "group_id": None, "group_verified": False} for m in metadata]
    splits, split_manifest = build_split(
        records, feature_schema=schema, held_out_subtype=args.held_out, seed=args.seed,
        strategy=SPLITS[args.split], data_mode="measured_public_dataset",
        sources=sources, generator=None)
    split_manifest["sampling"] = {"per_file": args.per_file, "seed": args.seed,
                                  "method": metadata[0]["sampling"]["method"]}
    split_manifest["record_metadata"] = {}
    partitions = {}
    for name, rows in splits.items():
        features, labels = model_inputs(rows)
        partitions[name] = [{"id": r.record_id, "x": x, "y": y, "subtype": r.subtype}
                            for r, x, y in zip(rows, features, labels)]
        for r in rows:
            split_manifest["record_metadata"][r.record_id] = {
                "label": r.label, "subtype": r.subtype, "group_id": r.group_id,
                "source": r.source}
    for name, rows in splits.items():
        print(f"{name}: {len(rows)} rows {dict(Counter(r.subtype for r in rows))}", flush=True)
    print(f"exclusions: {split_manifest['exclusion_counts']}", flush=True)

    limitations = [
        SPLIT_LIMITATION[SPLITS[args.split]],
        "Labels come from archive folder names checked for protocol consistency, not from an "
        "official per-row label.",
        f"Bounded sample of {args.per_file} rows per CSV; class balance reflects the sample, "
        "not the traffic mix.",
        "Reviewed within the evaluation package only; treat as a pilot, not a benchmark "
        "result.",
    ]
    _, results, count = run_policies(
        partitions, split_manifest, seed=args.seed, output=args.output,
        data_mode="measured_public_dataset",
        description=f"Exploratory CICIoT2023 pilot ({args.split} split), held-out DDoS "
                    f"subtype {args.held_out}.",
        extra_manifest={"dataset": "CICIoT2023", "archive_sha256": ARCHIVE_SHA256,
                        "held_out_subtype": args.held_out, "group_strategy":
                        SPLITS[args.split], "label_consistency": consistency,
                        "limitations": limitations},
        log=lambda message: print(message, flush=True),
        hist_gradient_boosting=args.hist_gradient_boosting, profile=args.profile, support=support,
        support_budget=args.support_budget)
    print(f"EXPLORATORY PUBLIC PILOT ({args.held_out} held out, {args.split}): wrote {count} predictions "
          f"to {args.output}")


if __name__ == "__main__":
    main()
