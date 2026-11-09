"""Independent review of the exploratory CICIoT2023 pilot. Offline, CPU only.

``labels``  checks every complete pilot CSV against its candidate flood protocol.
``splits``  re-reads each run's records from the raw files by ``record_id`` and
            re-checks leakage, held-out isolation, labels and metrics without
            using the code path that built the split.
``summary`` aggregates key metrics over runs (seeds, split strategies, scenarios).
"""

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

from ushield.data.audit import file_label_consistency
from ushield.data.core import feature_hash
from ushield.evaluation.evaluate import check_metrics_file, recompute
from ushield.replay import _manifest, _split_manifest

KEY_METRICS = (("id", "coverage"), ("id", "attack_recall"), ("id", "benign_fpr"),
               ("ood", "coverage"), ("ood", "attack_recall"), ("ood", "attack_abstention_rate"),
               ("ood", "benign_abstention_rate"))


def review_labels(raw_root, sources_path, output):
    sources = json.loads(Path(sources_path).read_text(encoding="utf-8"))["sources"]
    report = file_label_consistency(raw_root, sources)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for row in report["files"]:
        means = " ".join(f"{k}={v:.3f}" for k, v in row["means"].items())
        print(f"{row['path']}: {row['valid_rows']} valid rows, {means}, "
              f"{'ok' if row['passed'] else 'FAILED'}")
    return report["passed"]


def _raw_hashes(raw_root, sources, needed):
    """Feature hash for each needed ``sha:line``, read directly from the raw files."""
    by_sha = {s["sha256"]: s for s in sources}
    wanted = defaultdict(set)
    for record_id in needed:
        sha, line = record_id.split(":")
        if sha not in by_sha:
            raise ValueError(f"record {record_id} has no source file")
        wanted[sha].add(int(line))
    hashes = {}
    for sha, lines in wanted.items():
        with (Path(raw_root) / by_sha[sha]["path"]).open(newline="", encoding="utf-8-sig") as stream:
            reader = csv.reader(stream)
            next(reader)
            while True:
                line = reader.line_num + 1
                cells = next(reader, None)
                if cells is None:
                    break
                if line in lines:
                    hashes[f"{sha}:{line}"] = feature_hash(float(c) for c in cells)
    missing = set(needed) - set(hashes)
    if missing:
        raise ValueError(f"{len(missing)} record IDs not found in the raw files")
    return hashes


def review_splits(raw_root, sources_path, runs, output):
    sources = json.loads(Path(sources_path).read_text(encoding="utf-8"))["sources"]
    by_sha = {s["sha256"]: s for s in sources}
    loaded = []
    for run in runs:
        manifest = _manifest(run)
        split = _split_manifest(run, manifest)  # digest, membership and metadata checks
        loaded.append((run, manifest, split))
    needed = {rid for _, _, split in loaded for ids in split["membership"].values() for rid in ids}
    hashes = _raw_hashes(raw_root, sources, needed)
    report, ok = {}, True
    for run, manifest, split in loaded:
        held = split["held_out_subtype"]
        partition_of_hash, files = {}, defaultdict(set)
        checks = {"feature_twin_crosses_partitions": 0, "label_differs_from_source": 0,
                  "held_out_outside_ood": 0, "known_inside_ood": 0, "file_crosses_partitions": 0}
        for partition, ids in split["membership"].items():
            for rid in ids:
                h = hashes[rid]
                if partition_of_hash.setdefault(h, partition) != partition:
                    checks["feature_twin_crosses_partitions"] += 1
                source = by_sha[rid.split(":")[0]]
                meta = split["record_metadata"][rid]
                if (meta["label"], meta["subtype"]) != (source["label"], source["subtype"]):
                    checks["label_differs_from_source"] += 1
                if source["subtype"] == held and partition != "ood_attack":
                    checks["held_out_outside_ood"] += 1
                if source["subtype"] != held and partition == "ood_attack":
                    checks["known_inside_ood"] += 1
                if partition != "ood_attack":
                    files[source["path"]].add(partition)
        if split["group_strategy"] == "exploratory_file_disjoint":
            checks["file_crosses_partitions"] = sum(len(p) > 1 for p in files.values())
        _, results = recompute(run)
        check_metrics_file(run, results)  # raises if metrics.json differs
        passed = not any(checks.values())
        ok &= passed
        report[str(run)] = {"strategy": split["group_strategy"], "held_out": held,
                            "seed": manifest["seed"], "checks": checks,
                            "metrics_recomputed": True, "passed": passed}
        print(f"{run}: {'ok' if passed else 'FAILED'} {checks}")
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return ok


def opinion_saturation(run, threshold=0.99):
    """Share of sl_support rows whose exported uncertainty is at least ``threshold``."""
    counts = defaultdict(lambda: [0, 0])
    with (run / "predictions.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["policy"] == "sl_support":
                key = f"{row['evaluation']}_{'attack' if row['truth'] == '1' else 'benign'}"
                counts[key][0] += float(row["uncertainty"]) >= threshold
                counts[key][1] += 1
    return {key: hit / total for key, (hit, total) in sorted(counts.items())}


def summarize(runs, output):
    grouped = defaultdict(list)
    scales = defaultdict(list)
    saturation = defaultdict(lambda: defaultdict(list))
    for run in runs:
        manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        results = json.loads((run / "metrics.json").read_text(encoding="utf-8"))["results"]
        key = (manifest["group_strategy"], manifest["held_out_subtype"])
        scales[key].append(manifest["support_distance_scale"])
        for name, share in opinion_saturation(run).items():
            saturation[key][name].append(share)
        for model, policies in results.items():
            for policy, evaluations in policies.items():
                for evaluation, metric in KEY_METRICS:
                    value = evaluations[evaluation]["rates"][metric]
                    grouped[(*key, model, policy, f"{evaluation}_{metric}")].append(value)
    table = {}
    for key, values in sorted(grouped.items()):
        defined = [v for v in values if v is not None]
        table["|".join(key)] = {"runs": len(values), "undefined": len(values) - len(defined),
                                "mean": statistics.fmean(defined) if defined else None,
                                "min": min(defined, default=None), "max": max(defined, default=None)}
    saturated = {"|".join(k): {name: statistics.fmean(v) for name, v in sorted(rows.items())}
                 for k, rows in sorted(saturation.items())}
    document = {"metrics": table,
                "support_distance_scale": {"|".join(k): v for k, v in sorted(scales.items())},
                "sl_support_share_u_at_least_0.99": saturated}
    output.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n", encoding="utf-8")

    def cell(key):
        entry = table.get(key)
        if not entry or entry["mean"] is None:
            return "n/a"
        return f"{entry['mean']:.3f} [{entry['min']:.3f}–{entry['max']:.3f}]"
    print("| Split | Held out | Model | Policy | " +
          " | ".join(f"{e} {m}" for e, m in KEY_METRICS) + " |")
    for strategy, held in sorted({(k[0], k[1]) for k in grouped}):
        for model in ("logistic_regression", "random_forest"):
            for policy in ("no_rejection", "margin", "sl_support"):
                prefix = f"{strategy}|{held}|{model}|{policy}"
                print(f"| {strategy} | {held} | {model} | {policy} | " + " | ".join(
                    cell(f"{prefix}|{e}_{m}") for e, m in KEY_METRICS) + " |")
    for key, values in sorted(scales.items()):
        print(f"scale {key}: " + ", ".join(f"{v:.4g}" for v in values))
    for key, shares in saturated.items():
        print(f"u>=0.99 {key}: " + ", ".join(f"{n}={v:.3f}" for n, v in shares.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("labels", "splits", "summary"))
    parser.add_argument("runs", nargs="*", type=Path)
    parser.add_argument("--raw-root", type=Path, default=Path("data/raw"))
    parser.add_argument("--sources", type=Path, default=Path("data/raw/pilot_sources_observed.json"))
    parser.add_argument("--output", type=Path, required=True, help="new JSON report path")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new path")
    if args.command != "labels" and not args.runs:
        parser.error("give at least one run directory")
    try:
        if args.command == "labels":
            passed = review_labels(args.raw_root, args.sources, args.output)
        elif args.command == "splits":
            passed = review_splits(args.raw_root, args.sources, args.runs, args.output)
        else:
            summarize(args.runs, args.output)
            passed = True
    except (OSError, ValueError, KeyError, csv.Error) as error:
        parser.exit(1, f"ERROR: {error}\n")
    if not passed:
        parser.exit(1, "REVIEW FAILED\n")


if __name__ == "__main__":
    main()
