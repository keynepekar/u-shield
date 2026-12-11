"""Reproduce the frozen-forest support ablation and the independent transfer pilot."""

import argparse
import csv
import hashlib
import io
import json
import math
import platform
import random
from collections import Counter
from dataclasses import replace
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import scipy
import sklearn
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from ushield.compiled_support import blocked_cdist
from ushield.data import build_split, feature_hash, sample_csv
from ushield.data.audit import ARCHIVE_SHA256, label_consistency, resolve_source_path
from ushield.data.core import sha256_file
from ushield.data.paired import build_paired_split
from ushield.evaluation.baselines import attack_probabilities, fit_calibrated
from ushield.evaluation.metrics import selective_metrics
from ushield.evaluation.policies import (
    apply_rejection, binary_decisions, fit_rejection_threshold, select_attack_threshold,
)
from ushield.evaluation.run import SUPPORT_NEIGHBORS, TARGET_COVERAGE, rejection_scores

TARGETS = ("ICMP", "SYN", "UDP")
SEEDS = (42, 43, 44)
PER_SOURCE_FILE = 1_000
PER_EXTERNAL_CLASS = 10_000
STRATEGY = "exploratory_file_disjoint"
MODE = "measured_public_dataset"
EXTERNAL_MEMBER = "CIC_IoMT_2024_WiFi_MQTT_test.csv"
# No IAT (capture stamp in CICIoMT2024), window count, byte sum or rate.
# Retain TTL, transport indicators, TCP flag statistics and packet size summaries.
TRANSFER_SCHEMA = (
    "Time_To_Live", "TCP", "UDP", "ICMP", "fin_flag_number", "syn_flag_number",
    "rst_flag_number", "psh_flag_number", "ack_flag_number", "Min", "Max", "AVG", "Std",
)
EXTERNAL_LABELS = {
    "Benign_test": "benign",
    "TCP_IP-DDoS-ICMP1_test": "ICMP1",
    "TCP_IP-DDoS-ICMP2_test": "ICMP2",
    "TCP_IP-DDoS-SYN_test": "SYN",
    "TCP_IP-DDoS-UDP1_test": "UDP1",
    "TCP_IP-DDoS-UDP2_test": "UDP2",
}


def source_sample(root, seed):
    manifest = json.loads((root / "pilot_sources_observed.json").read_text(encoding="utf-8"))
    sources = manifest["sources"]
    expected = {"benign": 4, "ICMP": 27, "SYN": 16, "UDP": 21}
    if (manifest["archive_sha256"] != ARCHIVE_SHA256
            or Counter(s["subtype"] for s in sources) != expected
            or len({s["path"] for s in sources}) != sum(expected.values())):
        raise ValueError("expected the verified expanded 68-file source")
    grouped, schema = {}, None
    for source in sources:
        rows, meta = sample_csv(
            resolve_source_path(root, source["path"]), source=source["path"],
            label=source["label"], subtype=source["subtype"], size=PER_SOURCE_FILE,
            seed=seed, expected_schema=schema, expected_sha256=source["sha256"],
        )
        schema = meta["feature_schema"]
        grouped.setdefault(source["subtype"], []).extend(rows)
    label_consistency(grouped, schema)
    sources = [{**source, "label_verified": True,
                "label_evidence": "CIC folder taxonomy and sampled protocol consistency"}
               for source in sources]
    return [row for rows in grouped.values() for row in rows], schema, sources


def features(rows):
    return [row.features for row in rows]


def labels(rows):
    return [row.label for row in rows]


def fit_forest(split, seed):
    train, calibration, validation = (split[p] for p in ("train", "calibration", "validation"))
    forest = fit_calibrated("random_forest", features(train), labels(train),
                            features(calibration), labels(calibration), seed=seed)
    scaler = StandardScaler().fit(features(train))
    probabilities = attack_probabilities(forest, features(validation))
    threshold = select_attack_threshold(probabilities, labels(validation))["attack_threshold"]
    return forest, scaler, probabilities, threshold


def score_reference(scaler, reference, validation, evaluations):
    normalized = scaler.transform(features(reference))
    distances = {
        name: blocked_cdist(normalized, scaler.transform(rows), neighbors=SUPPORT_NEIGHBORS)
        for name, rows in {"validation": features(validation), **evaluations}.items()
    }
    if any(not np.isfinite(values).all() for values in distances.values()):
        raise ValueError("all support distances must be finite")
    return distances


def summarize(truth, base, scores, cutoff):
    return selective_metrics(truth, apply_rejection(base, scores, cutoff))


def ablation(records, schema, sources, seed, target):
    arms, plan = build_paired_split(
        records, feature_schema=schema, held_out_subtype=target, seed=seed,
        strategy=STRATEGY, data_mode=MODE, sources=sources,
    )
    held = arms["held_out"]
    forest, scaler, _, threshold = fit_forest(held, seed)
    evaluations = {
        "id": held["id_test"],
        "ood": [row for row in held["id_test"] if row.label == 0] + held["ood_attack"],
    }
    base = {
        name: binary_decisions(attack_probabilities(forest, features(rows)), threshold)
        for name, rows in evaluations.items()
    }
    result = {"seed": seed, "target": target, "attack_threshold": threshold,
              "exposure": plan["exposure"], "reference_rows": len(held["train"]),
              "target_test_files": len(plan["target_test_groups"]),
              "reference_exposure_files": len(plan["exposure_pool_groups"]),
              "baseline": {name: selective_metrics(labels(rows), base[name])
                           for name, rows in evaluations.items()},
              "arms": {}}
    for name, arm in arms.items():
        distances = score_reference(scaler, arm["train"], held["validation"],
                                    {key: features(rows) for key, rows in evaluations.items()})
        cutoff = fit_rejection_threshold(distances["validation"], TARGET_COVERAGE)
        result["arms"][name] = {
            "validation": cutoff,
            **{key: summarize(labels(rows), base[key], distances[key], cutoff["threshold"])
               for key, rows in evaluations.items()},
        }
    return result


def external_sample(archive):
    """Read only the publisher's test partition as preserved in the mirror."""
    seen, samples = Counter(), {name: [] for name in EXTERNAL_LABELS.values()}
    rng = random.Random(42)
    with ZipFile(archive) as bundle, bundle.open(EXTERNAL_MEMBER) as member:
        stream = io.TextIOWrapper(member, encoding="utf-8-sig", newline="")
        reader = csv.reader(stream)
        header = next(reader)
        if len(set(header)) != len(header):
            raise ValueError("external file has duplicate column names")
        columns = [header.index("Duration" if key == "Time_To_Live" else key)
                   for key in TRANSFER_SCHEMA]
        label_column = header.index("label")
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"inconsistent external row width on line {reader.line_num}")
            label = row[label_column]
            seen[label] += 1
            if label not in EXTERNAL_LABELS:
                continue
            sample = samples[EXTERNAL_LABELS[label]]
            index = seen[label] - 1 if seen[label] <= PER_EXTERNAL_CLASS else rng.randrange(seen[label])
            if index >= PER_EXTERNAL_CLASS:
                continue
            values = tuple(float(row[i]) for i in columns)
            if not all(math.isfinite(v) for v in values):
                raise ValueError(f"nonfinite sample on line {reader.line_num}")
            if index == len(sample):
                sample.append(values)
            else:
                sample[index] = values
    if not all(samples.values()):
        raise ValueError(f"missing expected external labels, available: {sorted(seen)}")
    return samples, dict(seen)


def transfer(records, schema, sources, seed, external):
    columns = [schema.index(name) for name in TRANSFER_SCHEMA]
    projected = [replace(row, features=tuple(row.features[i] for i in columns)) for row in records]
    split, plan = build_split(projected, feature_schema=TRANSFER_SCHEMA, held_out_subtype="UDP",
                              seed=seed, strategy=STRATEGY, data_mode=MODE, sources=sources)
    forest, scaler, validation_probabilities, threshold = fit_forest(split, seed)
    development = {feature_hash(row.features) for key in ("train", "calibration", "validation")
                   for row in split[key]}
    source_id = split["id_test"]
    source_udp = [row for row in source_id if row.label == 0] + split["ood_attack"]
    batches = {
        "source_id": (features(source_id), labels(source_id)),
        "source_udp": (features(source_udp), labels(source_udp)),
    }
    external_attacks = {name: rows for name, rows in external.items() if name != "benign"}
    external_attacks.update(ICMP=external["ICMP1"] + external["ICMP2"],
                            UDP=external["UDP1"] + external["UDP2"])
    for target, rows in external_attacks.items():
        batches[f"external_{target}"] = (
            external["benign"] + rows,
            [0] * len(external["benign"]) + [1] * len(rows),
        )
    distances = score_reference(scaler, split["train"], split["validation"],
                                {key: rows for key, (rows, _) in batches.items()})
    support = fit_rejection_threshold(distances["validation"], TARGET_COVERAGE)
    margin = fit_rejection_threshold(
        rejection_scores("margin", validation_probabilities, threshold, [], 1), TARGET_COVERAGE)
    result = {"seed": seed, "attack_threshold": threshold, "support_validation": support,
              "margin_validation": margin, "source_exclusions": plan["exclusion_counts"],
              "batches": {}}
    for name, (rows, truth) in batches.items():
        probabilities = attack_probabilities(forest, rows)
        base = binary_decisions(probabilities, threshold)
        margin_scores = rejection_scores("margin", probabilities, threshold, [], 1)
        policies = {
            "forest": base,
            "margin": apply_rejection(base, margin_scores, margin["threshold"]),
            "support": apply_rejection(base, distances[name], support["threshold"]),
        }
        included = {
            "all": list(range(len(rows))),
            "novel": [i for i, row in enumerate(rows) if feature_hash(row) not in development],
        }
        result["batches"][name] = {
            cohort: {policy: selective_metrics([truth[i] for i in indices],
                                               [decisions[i] for i in indices])
                     for policy, decisions in policies.items()}
            for cohort, indices in included.items() if indices
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("ablation", "transfer"))
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--external-zip", type=Path)
    args = parser.parse_args()
    if (args.mode == "transfer") != bool(args.external_zip):
        parser.error("transfer requires --external-zip; ablation does not")
    if args.output.exists():
        parser.error("use a new output path")
    result = {"analysis": args.mode, "data_mode": MODE, "source_archive_sha256": ARCHIVE_SHA256,
              "script_sha256": sha256_file(__file__), "source_rows_per_file": PER_SOURCE_FILE,
              "python": platform.python_version(), "numpy": np.__version__,
              "scipy": scipy.__version__, "scikit_learn": sklearn.__version__, "results": []}
    if args.external_zip:
        external, seen = external_sample(args.external_zip)
        result.update(external_zip_sha256=sha256_file(args.external_zip),
                      external_member=EXTERNAL_MEMBER, external_rows_by_label=seen,
                      external_cap_per_label=PER_EXTERNAL_CLASS, feature_schema=TRANSFER_SCHEMA)
        print("External label inventory frozen.", flush=True)
    with threadpool_limits(limits=1):
        for seed in SEEDS:
            records, schema, sources = source_sample(args.raw, seed)
            source_digest = hashlib.sha256(json.dumps(
                sorted((s["path"], s["sha256"]) for s in sources)).encode()).hexdigest()
            if result.setdefault("source_index_sha256", source_digest) != source_digest:
                raise ValueError("source inventory changed between seeds")
            if args.mode == "ablation":
                for target in TARGETS:
                    result["results"].append(ablation(records, schema, sources, seed, target))
                    print(f"ablation: {target}, seed {seed}", flush=True)
            else:
                result["results"].append(transfer(records, schema, sources, seed, external))
                print(f"transfer: seed {seed}", flush=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
