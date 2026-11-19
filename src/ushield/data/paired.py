"""Plan an offline comparison of training exposure on a fixed test set."""

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from .core import PARTITIONS, _validate_partitions, build_split, feature_hash, fixture

GROUP_STRATEGIES = ("verified_capture", "exploratory_file_disjoint")


def validate_paired_split(arms, *, feature_schema, held_out_subtype, strategy):
    """Check the pair against actual source records before any model is fit."""
    if strategy not in GROUP_STRATEGIES:
        raise ValueError("paired splits require file-disjoint or verified capture groups")
    if set(arms) != {"held_out", "exposed"}:
        raise ValueError("held_out and exposed arms are required")
    held, exposed = arms["held_out"], arms["exposed"]
    for name, splits in arms.items():
        _validate_partitions(splits, feature_schema=feature_schema,
                             held_out_subtype=held_out_subtype, strategy=strategy,
                             allow_target_train=name == "exposed")
    for partition in PARTITIONS[1:]:
        if held[partition] != exposed[partition]:
            raise ValueError(f"paired {partition} records differ")

    before = {r.record_id: r for r in held["train"]}
    after = {r.record_id: r for r in exposed["train"]}
    class_counts = Counter(r.label for r in before.values())
    if class_counts != Counter(r.label for r in after.values()):
        raise ValueError("paired train class counts differ")
    if any(before[rid] != after[rid] for rid in before.keys() & after.keys()):
        raise ValueError("retained train records differ")
    removed = [before[rid] for rid in before.keys() - after.keys()]
    added = [after[rid] for rid in after.keys() - before.keys()]
    if (not added or any(r.label != 1 for r in removed)
            or any(r.subtype != held_out_subtype for r in added)):
        raise ValueError("exposure must replace only known attack rows with target attack rows")
    if len(added) > class_counts[1] // 4:
        raise ValueError("paired train replacements exceed the exposure budget")
    fit_hashes = {feature_hash(r.features) for partition in ("train", "calibration", "validation")
                  for r in held[partition]}
    if any(feature_hash(r.features) in fit_hashes for r in added):
        raise ValueError("exposure feature twin enters fitting in the held-out arm")
    return True


def build_paired_split(records, *, feature_schema, held_out_subtype, seed=42,
                       strategy="verified_capture", data_mode="synthetic_smoke_test",
                       sources=None):
    """Freeze the pair before training, with at most a quarter of train attacks replaced."""
    if strategy not in GROUP_STRATEGIES:
        raise ValueError("paired splits require file-disjoint or verified capture groups")
    held, reference = build_split(records, feature_schema=feature_schema,
                                  held_out_subtype=held_out_subtype, seed=seed,
                                  strategy=strategy, data_mode=data_mode, sources=sources)
    target_groups = defaultdict(list)
    for row in held["ood_attack"]:
        group = row.group_id if strategy == "verified_capture" else row.source
        target_groups[group].append(row)
    groups = sorted(target_groups)
    if len(groups) < 2:
        raise ValueError("paired split requires at least two target groups")
    rng = random.Random(seed)
    rng.shuffle(groups)
    test_groups = set(groups[:(len(groups) + 1) // 2])
    target_test = [row for group in test_groups for row in target_groups[group]]
    test_hashes = {feature_hash(r.features) for r in target_test}
    pool = [r for group in groups if group not in test_groups for r in target_groups[group]]
    eligible = [r for r in pool if feature_hash(r.features) not in test_hashes]
    attacks = [r for r in held["train"] if r.label == 1]
    count = min(len(eligible), len(attacks) // 4)
    if count == 0:
        raise ValueError("paired split cannot replace a train attack within the exposure budget")
    removed = {r.record_id for r in rng.sample(attacks, count)}
    added = rng.sample(eligible, count)
    held["ood_attack"] = sorted(target_test, key=lambda r: r.record_id)
    exposed = {partition: list(rows) for partition, rows in held.items()}
    exposed["train"] = sorted([r for r in held["train"] if r.record_id not in removed] + added,
                              key=lambda r: r.record_id)
    arms = {"held_out": held, "exposed": exposed}
    validate_paired_split(arms, feature_schema=feature_schema,
                          held_out_subtype=held_out_subtype, strategy=strategy)
    manifest = {key: reference[key] for key in (
        "data_mode", "seed", "feature_schema", "feature_schema_sha256", "group_strategy",
        "held_out_subtype", "sources", "limitations", "ood_benign_reference")}
    manifest.update({
        "schema_version": 1,
        "artifact": "paired_split_plan",
        "target_test_groups": sorted(test_groups),
        "exposure_pool_groups": sorted(set(groups) - test_groups),
        "exposure": {"reference_train_attacks": len(attacks), "pool_rows": len(pool),
                     "pool_test_twins_excluded": len(pool) - len(eligible), "replacements": count},
        "reference_exclusion_counts": reference["exclusion_counts"],
        "membership": {name: {p: [r.record_id for r in rows] for p, rows in splits.items()}
                       for name, splits in arms.items()},
    })
    return arms, manifest


def write_paired_fixture(output, seed=42):
    """Write a model-free synthetic split plan to a new JSON file."""
    records, schema = fixture(seed)
    _, manifest = build_paired_split(records, feature_schema=schema,
                                     held_out_subtype="ddos_beta", seed=seed)
    manifest["generator"] = {"name": "ushield.data.fixture", "version": 1, "seed": seed}
    with Path(output).open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return manifest
