"""Shared record contract, deterministic fixture, split policy and validation."""

import csv
import hashlib
import heapq
import json
import math
import random
import struct
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


PARTITIONS = ("train", "calibration", "validation", "id_test", "ood_attack")
STRATEGIES = ("verified_capture", "exploratory_feature_hash", "exploratory_file_disjoint")
RESERVED = {"record_id", "label", "truth", "subtype", "split", "group_id",
            "source", "source_file", "provenance", "capture_id", "y", "id"}


def schema_check(names):
    if not names or len(set(names)) != len(names) or any(not n.strip() for n in names):
        raise ValueError("feature schema must have unique nonempty names")
    if any(n.strip().lower().replace(" ", "_") in RESERVED for n in names):
        raise ValueError("labels and provenance cannot be features")


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def feature_hash(features):
    """Hash finite IEEE float64 vectors; numeric aliases and signed zero agree."""
    values = tuple(float(v) for v in features)
    if not values or not all(math.isfinite(v) for v in values):
        raise ValueError("features must be nonempty and finite")
    return hashlib.sha256(struct.pack(f"!{len(values)}d",
                                     *(0.0 if v == 0 else v for v in values))).hexdigest()


@dataclass(frozen=True)
class Record:
    record_id: str
    features: tuple
    label: int
    subtype: str
    group_id: str | None = None
    group_verified: bool = False
    source: str = "synthetic"


def load_csv(path, *, source, label, subtype, group_id=None, group_verified=False,
             expected_schema=None):
    """Return records plus source metadata. No invalid row is silently dropped.

    IDs use the source SHA and physical starting line, independent of checkout.
    Non-numeric cells become NaN and are explicitly excluded by build_split.
    Wrong column counts fail rather than shifting features.
    """
    digest = sha256_file(path)
    rows = []
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream)
        names = next(reader, [])
        schema_check(names)
        if expected_schema is not None and list(expected_schema) != names:
            raise ValueError("feature schema/order differs from declared schema")
        while True:
            line = reader.line_num + 1
            cells = next(reader, None)
            if cells is None:
                break
            if len(cells) != len(names):
                raise ValueError(f"wrong column count at {source}:{line}")
            try:
                values = tuple(map(float, cells))
            except ValueError:
                values = (math.nan,) * len(names)
            rows.append(Record(f"{digest}:{line}", values, label, subtype,
                               group_id, group_verified, source))
    return rows, {"path": source, "sha256": digest, "size_bytes": Path(path).stat().st_size,
                  "feature_schema": names, "label": label, "subtype": subtype,
                  "group_id": group_id, "group_verified": group_verified}


def sample_csv(path, *, source, label, subtype, size, seed, expected_schema=None,
               expected_sha256=None):
    """Deterministic uniform sample of physical rows, streamed from disk.

    Each row is ranked by SHA-256 of ``seed:file_sha:line`` and the ``size``
    smallest ranks are kept, so the sample depends only on the file bytes and
    the seed. IDs match ``load_csv`` (``file_sha:physical_line``). Invalid rows
    can be sampled; they become NaN records for explicit split exclusion.
    """
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError("sample size must be a positive integer")
    digest = sha256_file(path)
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError(f"source SHA-256 mismatch: {source}")
    kept, total = [], 0  # max-heap on rank via negation
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream)
        names = next(reader, [])
        schema_check(names)
        if expected_schema is not None and list(expected_schema) != names:
            raise ValueError("feature schema/order differs from declared schema")
        while True:
            line = reader.line_num + 1
            cells = next(reader, None)
            if cells is None:
                break
            if len(cells) != len(names):
                raise ValueError(f"wrong column count at {source}:{line}")
            total += 1
            digest_rank = hashlib.sha256(f"{seed}:{digest}:{line}".encode()).digest()
            # Unsigned big-endian integers preserve the order of fixed-width digest bytes.
            priority = -int.from_bytes(digest_rank, "big")
            if len(kept) < size:
                heapq.heappush(kept, (priority, line, cells))
            elif priority > kept[0][0]:
                heapq.heapreplace(kept, (priority, line, cells))
    records = []
    for _, line, cells in sorted(kept, key=lambda item: item[1]):
        try:
            values = tuple(map(float, cells))
        except ValueError:
            values = (math.nan,) * len(names)
        records.append(Record(f"{digest}:{line}", values, label, subtype, None, False, source))
    return records, {"path": source, "sha256": digest, "size_bytes": Path(path).stat().st_size,
                     "feature_schema": names, "label": label, "subtype": subtype,
                     "rows_total": total, "rows_sampled": len(records),
                     "sampling": {"method": "smallest SHA-256(seed:file_sha:line) ranks",
                                  "seed": seed, "requested": size}}


def model_inputs(records):
    """Only features enter X; metadata remains separate."""
    records = list(records)
    for r in records:
        feature_hash(r.features)
    if records and len({len(r.features) for r in records}) != 1:
        raise ValueError("inconsistent feature lengths")
    return [list(r.features) for r in records], [r.label for r in records]


def _check_records(records, schema):
    schema_check(schema)
    ids = set()
    for r in records:
        if not r.record_id or r.record_id in ids:
            raise ValueError("empty or duplicate record_id")
        ids.add(r.record_id)
        if type(r.label) is not int or r.label not in (0, 1) or not r.subtype:
            raise ValueError("binary label and nonempty subtype required")
        if len(r.features) != len(schema):
            raise ValueError("feature vector length does not match schema")
        if r.group_verified and not r.group_id:
            raise ValueError("verified group requires a group_id")
    subtype_labels = defaultdict(set)
    for r in records:
        subtype_labels[r.subtype].add(r.label)
    if any(len(labels) != 1 for labels in subtype_labels.values()):
        raise ValueError("subtype maps to conflicting binary labels")


def build_split(records, *, feature_schema, held_out_subtype, seed=42,
                strategy="verified_capture", data_mode="synthetic_smoke_test",
                sources=None, generator=None):
    """Resolve invalid/conflicting/OOD-twin rows before deterministic splitting.

    Known components connect capture groups AND exact feature twins. The
    exploratory strategy connects feature twins only, without independence claims.
    Component buckets by label signature are balanced to 55/15/15/15 targets;
    large components can prevent those ratios or even a feasible split.
    """
    records = list(records)
    _check_records(records, feature_schema)
    if strategy not in STRATEGIES:
        raise ValueError("unknown group strategy")
    if data_mode not in ("synthetic_smoke_test", "measured_public_dataset"):
        raise ValueError("unknown data mode")
    if data_mode == "measured_public_dataset":
        source_map = {s["path"]: s for s in (sources or [])}
        for r in records:
            s = source_map.get(r.source)
            if not s or s.get("label_verified") is not True or not s.get("label_evidence"):
                raise ValueError("public split requires verified source labels and label evidence")
            if (s.get("label"), s.get("subtype")) != (r.label, r.subtype):
                raise ValueError("record metadata differs from verified source mapping")
            if not s.get("sha256") or not r.record_id.startswith(s["sha256"] + ":"):
                raise ValueError("public record_id must derive from source SHA and line")
            if strategy == "verified_capture" and (not s.get("group_evidence") or
                    s.get("group_id") != r.group_id or s.get("group_verified") is not True):
                raise ValueError("public capture split requires source group evidence")
    if strategy == "verified_capture" and any(not r.group_verified for r in records):
        raise ValueError("verified_capture requires independently verified capture groups; "
                         "CSV part names do not establish independence")
    exclusions, valid, hashes = [], [], {}
    for r in records:
        try:
            hashes[r.record_id] = feature_hash(r.features)
            valid.append(r)
        except (TypeError, ValueError, OverflowError):
            exclusions.append({"record_id": r.record_id, "reason": "invalid_features"})
    held = [r for r in valid if r.subtype == held_out_subtype]
    if not held or any(r.label != 1 for r in held):
        raise ValueError("held-out subtype must contain valid DDoS rows")
    held_hashes = {hashes[r.record_id] for r in held}
    held_groups = {r.group_id for r in held}
    labels = defaultdict(set)
    for r in valid:
        labels[hashes[r.record_id]].add(r.label)
    conflicts = {h for h, ys in labels.items() if len(ys) > 1}
    # File-disjoint mode: a vector seen in two known files would cross partitions.
    known_files = defaultdict(set)
    for r in valid:
        if r.subtype != held_out_subtype:
            known_files[hashes[r.record_id]].add(r.source)
    # Keep OOD rows even if a known label conflicts; exclude their known twins.
    known = []
    for r in valid:
        if r.subtype == held_out_subtype:
            continue
        h = hashes[r.record_id]
        reason = ("held_out_feature_collision" if h in held_hashes else
                  "label_conflict" if h in conflicts else
                  "held_out_capture_group" if strategy == "verified_capture"
                  and r.group_id in held_groups else
                  "cross_file_feature_twin" if strategy == "exploratory_file_disjoint"
                  and len(known_files[h]) > 1 else None)
        if reason:
            exclusions.append({"record_id": r.record_id, "reason": reason})
        else:
            known.append(r)
    # Union-find joins groups linked by exact features. Never split a component.
    parent = {}
    def root(value):
        parent.setdefault(value, value)
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value
    first_hash = {}
    for r in known:
        key = r.group_id if strategy == "verified_capture" else hashes[r.record_id]
        root(key)
        h = hashes[r.record_id]
        if h in first_hash:
            parent[root(key)] = root(first_hash[h])
        else:
            first_hash[h] = key
    components = defaultdict(list)
    for r in known:
        key = r.group_id if strategy == "verified_capture" else hashes[r.record_id]
        components[root(key)].append(r)
    buckets = defaultdict(list)
    for rows in components.values():
        buckets[tuple(sorted({r.label for r in rows}))].append(rows)
    splits = {p: [] for p in PARTITIONS}
    rng = random.Random(seed)
    targets = (0.55, 0.15, 0.15, 0.15)
    allocated = [Counter() for _ in range(4)]
    if strategy == "exploratory_file_disjoint":
        # Each known file goes whole to one partition: per subtype, files are
        # shuffled with the seed and dealt to train, calibration, validation, id_test.
        buckets = {}
        files = defaultdict(set)
        for r in known:
            files[r.subtype].add(r.source)
        partition_of = {}
        for subtype in sorted(files):
            ordered = sorted(files[subtype])
            rng.shuffle(ordered)
            for index, source in enumerate(ordered):
                partition_of[source] = PARTITIONS[index % 4]
        for r in known:
            splits[partition_of[r.source]].append(r)
    # Place mixed-class components first, then fill missing classes globally.
    # Resetting class coverage per bucket could refuse a feasible mixed split.
    for signature in sorted(buckets, key=lambda s: (-len(s), s)):
        groups = sorted(buckets[signature], key=lambda rs: min(r.record_id for r in rs))
        rng.shuffle(groups)
        for group in groups:
            index = min(range(4), key=lambda i: (
                -sum(allocated[i][label] == 0 for label in signature),
                sum(allocated[i][label] / targets[i] for label in signature)))
            splits[PARTITIONS[index]].extend(group)
            allocated[index].update(r.label for r in group)
    splits["ood_attack"] = held
    for rows in splits.values():
        rows.sort(key=lambda r: r.record_id)
    validate_split(splits, held_out_subtype=held_out_subtype, feature_schema=feature_schema,
                   strategy=strategy)
    schema_digest = hashlib.sha256(json.dumps(list(feature_schema),
                                  separators=(",", ":")).encode()).hexdigest()
    manifest = {
        "schema_version": 1, "data_mode": data_mode, "seed": seed,
        "feature_schema": list(feature_schema), "feature_schema_sha256": schema_digest,
        "group_strategy": strategy, "held_out_subtype": held_out_subtype,
        "sources": sources or [], "generator": generator,
        "requested_known_partition_ratios": (
            "whole files per known subtype, dealt by seeded shuffle across partitions"
            if strategy == "exploratory_file_disjoint" else dict(zip(PARTITIONS[:4], targets))),
        "limitations": (["Possible residual dependence between partitions; "
                          "exact feature grouping does not establish capture independence."]
                         if strategy == "exploratory_feature_hash" else
                         ["Files are kept whole, but numbered files are not verified to be "
                          "independent captures; vectors shared by two known files are excluded."]
                         if strategy == "exploratory_file_disjoint" else []),
        "membership": {p: [r.record_id for r in rows] for p, rows in splits.items()},
        "counts": {p: {"total": len(rows),
                       "by_class": dict(Counter(str(r.label) for r in rows)),
                       "by_subtype": dict(Counter(r.subtype for r in rows))}
                   for p, rows in splits.items()},
        "exclusions": sorted(exclusions, key=lambda e: e["record_id"]),
        "exclusion_counts": dict(Counter(e["reason"] for e in exclusions)),
        "feature_label_conflicts": len(conflicts),
        "ood_benign_reference": "reuses benign records from id_test",
    }
    included = [r.record_id for rows in splits.values() for r in rows]
    if set(included) | {e["record_id"] for e in exclusions} != {r.record_id for r in records}:
        raise ValueError("incomplete record accounting")
    return splits, manifest


def validate_split(splits, *, held_out_subtype, feature_schema,
                   strategy="verified_capture"):
    return _validate_partitions(splits, held_out_subtype=held_out_subtype,
                                feature_schema=feature_schema, strategy=strategy)


def _validate_partitions(splits, *, held_out_subtype, feature_schema, strategy,
                         allow_target_train=False):
    if set(splits) != set(PARTITIONS):
        raise ValueError("all five partitions are required")
    if strategy not in STRATEGIES:
        raise ValueError("unknown group strategy")
    _check_records([r for rows in splits.values() for r in rows], feature_schema)
    groups, hashes, hash_labels = {}, {}, {}
    for partition, rows in splits.items():
        if not rows:
            raise ValueError(f"empty partition: {partition}")
        if partition != "ood_attack" and {r.label for r in rows} != {0, 1}:
            raise ValueError(f"both classes required in {partition}; insufficient groups")
        for r in rows:
            target = r.subtype == held_out_subtype
            if (partition == "ood_attack" and (not target or r.label != 1)) or (
                    target and partition != "ood_attack"
                    and (not allow_target_train or partition != "train" or r.label != 1)):
                raise ValueError("held-out subtype isolation violated")
            h = feature_hash(r.features)
            if h in hashes and hashes[h] != partition:
                raise ValueError("feature twin crosses partitions")
            if h in hash_labels and hash_labels[h] != r.label:
                raise ValueError("feature vector has conflicting labels")
            hashes[h] = partition
            hash_labels[h] = r.label
            if strategy == "verified_capture":
                if not r.group_verified or not r.group_id:
                    raise ValueError("capture groups are not verified")
                if r.group_id in groups and groups[r.group_id] != partition:
                    raise ValueError("capture group crosses partitions")
                groups[r.group_id] = partition
            elif strategy == "exploratory_file_disjoint":
                if groups.setdefault(r.source, partition) != partition:
                    raise ValueError("a source file crosses partitions")
    return True


def fixture(seed=42):
    """Small original artificial fixture, including deliberate data defects."""
    rng = random.Random(seed)
    rows = []
    for label, subtype, mean in ((0, "benign", 0), (1, "ddos_alpha", 3),
                                  (1, "ddos_beta", 6)):
        for group in range(12):
            for index in range(2):
                rows.append(Record(f"{subtype}-{group}-{index}",
                                   tuple(rng.gauss(mean, 0.3) for _ in range(3)),
                                   label, subtype, f"{subtype}-capture-{group}", True))
    rows.append(Record("benign-duplicate", rows[0].features, 0, "benign",
                       rows[0].group_id, True))
    rows.append(Record("invalid-row", (math.nan, 0, 1), 0, "benign",
                       "invalid-capture", True))
    held_features = next(r.features for r in rows if r.subtype == "ddos_beta")
    rows.append(Record("known-ood-twin", held_features, 1, "ddos_alpha",
                       "known-twin-capture", True))
    return rows, ["synthetic_rate", "synthetic_length", "synthetic_interval"]


def write_fixture(output, seed=42):
    rows, schema = fixture(seed)
    splits, manifest = build_split(rows, feature_schema=schema,
                                   held_out_subtype="ddos_beta", seed=seed,
                                   generator={"name": "ushield.data.fixture", "version": 1,
                                              "seed": seed})
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / "split_manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (output / "records.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["record_id", *schema, "label", "subtype", "group_id", "split"])
        for partition, records in splits.items():
            for r in records:
                writer.writerow([r.record_id, *r.features, r.label, r.subtype,
                                 r.group_id, partition])
    return manifest
