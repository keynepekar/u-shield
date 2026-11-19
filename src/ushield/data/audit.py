"""Bounded CSV pilot acquisition from a local archive and disk-backed audit."""

import csv
import hashlib
import json
import math
import sqlite3
import zipfile
from collections import Counter
from pathlib import Path

from .core import feature_hash, schema_check, sha256_file


ARCHIVE_SHA256 = "e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd"
SOURCE_URL = "https://www.unb.ca/cic/datasets/iotdataset-2023.html"
CATEGORIES = {
    "Benign_Final": ("BenignTraffic", 0, "benign"),
    "DDoS-ICMP_Flood": ("DDoS-ICMP_Flood", 1, "ICMP"),
    "DDoS-SYN_Flood": ("DDoS-SYN_Flood", 1, "SYN"),
    "DDoS-UDP_Flood": ("DDoS-UDP_Flood", 1, "UDP"),
}


INDICATORS = ("ICMP", "syn_flag_number", "UDP")
# Each flood subtype must be dominated by its own protocol indicator and not the others.
SIGNATURE = {"ICMP": "ICMP", "SYN": "syn_flag_number", "UDP": "UDP"}
DOMINANT, ABSENT = 0.9, 0.1


RULE = (f"own flood indicator mean >= {DOMINANT}, other flood indicators < {ABSENT}; "
        f"benign has no indicator >= {DOMINANT}")


def _indicator_failures(name, subtype, means):
    expected = SIGNATURE.get(subtype)
    failures = []
    for indicator, mean in means.items():
        if indicator == expected and mean < DOMINANT:
            failures.append(f"{name}: {indicator} mean {mean:.3f} < {DOMINANT}")
        if indicator != expected and mean >= (ABSENT if expected else DOMINANT):
            failures.append(f"{name}: unexpected {indicator} mean {mean:.3f}")
    return failures


def label_consistency(records_by_subtype, schema):
    """Check candidate folder labels against flood protocol indicators.

    Uses mean ICMP, SYN-flag and UDP indicators over valid rows of each
    candidate subtype. This is consistency evidence for folder-derived labels,
    not an official per-row label. Raises if any subtype fails.
    """
    index = {name: schema.index(name) for name in INDICATORS}
    table, failures = {}, []
    for subtype, records in sorted(records_by_subtype.items()):
        valid = [r for r in records if all(math.isfinite(v) for v in r.features)]
        if not valid:
            raise ValueError(f"no valid sampled rows for {subtype}")
        means = {name: sum(r.features[i] for r in valid) / len(valid) for name, i in index.items()}
        table[subtype] = {"valid_rows": len(valid), "means": means}
        failures += _indicator_failures(subtype, subtype, means)
    if failures:
        raise ValueError("folder labels fail the protocol consistency check: " + "; ".join(failures))
    return {"rule": RULE, "indicators": list(INDICATORS), "by_subtype": table, "passed": True}


def resolve_source_path(raw_root, relative):
    """Resolve a source file beneath the configured raw data directory."""
    root = Path(raw_root).resolve()
    path = (root / relative).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError(f"source path leaves raw_root: {relative}")
    return path


def file_label_consistency(raw_root, sources):
    """Apply the same rule to every complete source file, streamed from disk.

    Each file is checked on all of its valid rows after its size and SHA-256
    match the source manifest. Returns a report; ``passed`` is False and
    ``failures`` lists each file that does not match its candidate subtype.
    """
    files, failures = [], []
    for source in sources:
        path = resolve_source_path(raw_root, source["path"])
        if path.stat().st_size != source["size_bytes"] or sha256_file(path) != source["sha256"]:
            raise ValueError(f"source size/hash mismatch: {source['path']}")
        sums, valid, invalid = None, 0, 0
        with path.open(newline="", encoding="utf-8-sig") as stream:
            reader = csv.reader(stream)
            header = next(reader, [])
            index = {name: header.index(name) for name in INDICATORS}
            sums = dict.fromkeys(INDICATORS, 0.0)
            for cells in reader:
                try:
                    values = [float(cell) for cell in cells]
                except ValueError:
                    invalid += 1
                    continue
                if len(values) != len(header) or not all(math.isfinite(v) for v in values):
                    invalid += 1
                    continue
                valid += 1
                for name, i in index.items():
                    sums[name] += values[i]
        if not valid:
            raise ValueError(f"no valid rows in {source['path']}")
        means = {name: total / valid for name, total in sums.items()}
        problems = _indicator_failures(source["path"], source["subtype"], means)
        failures += problems
        files.append({"path": source["path"], "subtype": source["subtype"], "valid_rows": valid,
                      "invalid_rows": invalid, "means": means, "passed": not problems})
        print(f"label check {source['path']}: {'ok' if not problems else 'FAILED'}", flush=True)
    return {"rule": RULE, "indicators": list(INDICATORS), "scope": "all valid rows of each file",
            "files": files, "failures": failures, "passed": not failures}


def pilot_members():
    return [(f"CSV/{folder}/{stem}{suffix}.pcap.csv", label, subtype)
            for folder, (stem, label, subtype) in CATEGORIES.items()
            for suffix in ("", "1", "2", "3")]


def prepare_pilot(archive_path, raw_root, *, all_files=False):
    """Verify the trusted archive SHA before reading the selected CSV members.

    Existing files are never overwritten. Per-member hashes are local observations,
    not a claim that the absent peer manifest has been checked.
    """
    digest = sha256_file(archive_path)
    if digest != ARCHIVE_SHA256:
        raise ValueError("archive SHA-256 mismatch; obtain a fresh copy before extraction")
    raw_root = Path(raw_root)
    manifest_path = raw_root / "pilot_sources_observed.json"
    if manifest_path.exists():
        raise FileExistsError("observed source manifest already exists")
    sources = []
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        selected = pilot_members()
        if all_files:
            selected = [
                (info.filename, label, subtype)
                for info in sorted(archive.infolist(), key=lambda entry: entry.filename)
                for folder, (stem, label, subtype) in CATEGORIES.items()
                if Path(info.filename).parent.as_posix() == f"CSV/{folder}"
                and Path(info.filename).name.removesuffix(".pcap.csv").removeprefix(stem).isdigit()
                and Path(info.filename).name.startswith(stem)
                and info.filename.endswith(".pcap.csv")
            ] + [entry for entry in selected if entry[0].endswith(
                tuple(f"/{stem}.pcap.csv" for stem, _, _ in CATEGORIES.values())
            )]
        for member, _, _ in selected:
            if names.count(member) != 1:
                raise ValueError(f"missing or ambiguous archive member: {member}")
        for member, label, subtype in selected:
            relative = member.removeprefix("CSV/")
            target = resolve_source_path(raw_root, relative)
            info = archive.getinfo(member)
            # Always read through ZipFile to validate the member CRC.
            member_digest = hashlib.sha256()
            existing = target.exists()
            target.parent.mkdir(parents=True, exist_ok=True)
            writer = None if existing else target.open("xb")
            try:
                with archive.open(info) as source:
                    for block in iter(lambda: source.read(1024 * 1024), b""):
                        member_digest.update(block)
                        if writer:
                            writer.write(block)
            except BaseException:
                if writer:
                    writer.close()
                    target.unlink()  # Only the new file created by this call.
                raise
            finally:
                if writer:
                    writer.close()
            checksum = member_digest.hexdigest()
            if target.stat().st_size != info.file_size or sha256_file(target) != checksum:
                raise ValueError(f"existing or extracted file differs from archive: {relative}")
            sources.append({"path": relative, "archive_member": member,
                            "sha256": checksum, "size_bytes": info.file_size,
                            "label": label, "subtype": subtype,
                            "label_verified": False, "group_id": None,
                            "group_verified": False})
            print(f"verified archive member: {relative}", flush=True)
    manifest = {
        "schema_version": 1, "source_url": SOURCE_URL,
        "archive_name": Path(archive_path).name, "archive_sha256": digest,
        "selection": ("all numbered and unnumbered members in the four pilot categories"
                      if all_files else "unnumbered plus parts 1, 2, 3 in each of four categories"),
        "peer_manifest_verification": "not available; local member hashes observed independently",
        "label_status": "candidate folder mapping; official DDoS taxonomy confirmed, "
                        "exact release folder mapping still requires evidence",
        "capture_status": "unverified; numbered parts do not establish independence",
        "sources": sources,
    }
    raw_root.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return manifest


def audit_csvs(raw_root, source_manifest, output):
    """Count valid/invalid rows, repeats and cross-file numeric-vector collisions.

    No fit, split, label verification or performance measurement occurs here.
    Only a per-file hash counter is resident in memory; the cross-file index is
    SQLite on disk. All invalid record IDs are exported separately.
    """
    output = Path(output)
    sources = source_manifest["sources"]
    if not sources or len({s["path"] for s in sources}) != len(sources):
        raise ValueError("nonempty distinct source files required")
    resolved = []
    for source in sources:
        path = resolve_source_path(raw_root, source["path"])
        if path.stat().st_size != source["size_bytes"] or sha256_file(path) != source["sha256"]:
            raise ValueError(f"source size/hash mismatch: {source['path']}")
        resolved.append(path)
    output.mkdir(parents=True, exist_ok=False)
    connection = sqlite3.connect(output / "feature_index.sqlite")
    connection.execute("CREATE TABLE vectors (hash BLOB, file INTEGER, n INTEGER, "
                       "PRIMARY KEY(hash,file)) WITHOUT ROWID")
    reports, schema = [], None
    try:
        with (output / "invalid_rows.csv").open("w", newline="", encoding="utf-8") as invalid:
            writer = csv.writer(invalid)
            writer.writerow(["source", "physical_line", "record_id", "reason"])
            for file_id, (source, path) in enumerate(zip(sources, resolved)):
                total, invalid_reasons, seen = 0, Counter(), Counter()
                with path.open(newline="", encoding="utf-8-sig") as stream:
                    reader = csv.reader(stream)
                    header = next(reader, [])
                    schema_check(header)
                    if schema is None:
                        schema = header
                    if schema != header:
                        raise ValueError(f"schema/order mismatch: {source['path']}")
                    while True:
                        line = reader.line_num + 1
                        cells = next(reader, None)
                        if cells is None:
                            break
                        total += 1
                        reason = None
                        if len(cells) != len(schema):
                            reason = "column_count"
                        else:
                            try:
                                values = tuple(map(float, cells))
                                if not all(math.isfinite(v) for v in values):
                                    reason = "non_finite"
                            except ValueError:
                                reason = "non_numeric"
                        if reason:
                            invalid_reasons[reason] += 1
                            writer.writerow([source["path"], line,
                                             f"{source['sha256']}:{line}", reason])
                        else:
                            seen[bytes.fromhex(feature_hash(values))] += 1
                connection.executemany("INSERT INTO vectors VALUES (?,?,?)",
                                       ((h, file_id, n) for h, n in seen.items()))
                connection.commit()
                bad = sum(invalid_reasons.values())
                reports.append({**source, "rows": total, "invalid_rows": bad,
                                "invalid_by_reason": dict(invalid_reasons),
                                "valid_rows": total - bad,
                                "unique_valid_vectors": len(seen),
                                "exact_repeat_rows": total - bad - len(seen)})
                print(f"audited {source['path']}: rows={total}, invalid={bad}, "
                      f"repeat_rows={total - bad - len(seen)}", flush=True)
        pair_rows = connection.execute(
            "SELECT a.file,b.file,count(*),sum(a.n*b.n) FROM vectors a "
            "JOIN vectors b ON a.hash=b.hash AND a.file<b.file GROUP BY a.file,b.file")
        pairs = [{"left": sources[a]["path"], "right": sources[b]["path"],
                  "shared_distinct_vectors": n, "matching_row_pairs": count}
                 for a, b, n, count in pair_rows]
        unique_global = connection.execute("SELECT count(DISTINCT hash) FROM vectors").fetchone()[0]
        # Candidate counts only: labels are not promoted to verified by this audit.
        conflicts = 0
        for a, b, n, _ in connection.execute(
                "SELECT a.file,b.file,count(*),0 FROM vectors a JOIN vectors b "
                "ON a.hash=b.hash AND a.file<b.file GROUP BY a.file,b.file"):
            if sources[a]["label"] != sources[b]["label"]:
                conflicts += n
        report = {
            "schema_version": 1, "data_mode": "measured_public_dataset",
            "operation": "input_audit_only", "public_dataset_performance": "not yet measured",
            "feature_schema": schema,
            "feature_schema_sha256": hashlib.sha256(json.dumps(schema, separators=(",", ":")).encode()).hexdigest(),
            "feature_count": len(schema), "sources": reports,
            "rows": sum(r["rows"] for r in reports),
            "invalid_rows": sum(r["invalid_rows"] for r in reports),
            "within_file_exact_repeat_rows": sum(r["exact_repeat_rows"] for r in reports),
            "global_unique_valid_vectors": unique_global,
            "global_exact_repeat_rows": sum(r["valid_rows"] for r in reports) - unique_global,
            "cross_file_pairs": pairs,
            "cross_label_shared_vector_pair_count": conflicts,
            "candidate_held_out_scenarios": ["ICMP", "SYN", "UDP"],
            "split_gate": {
                "verified_capture": "refused: no verified independent capture groups",
                "public_fit": "refused until exact folder labels and source provenance are verified",
                "exploratory": "not constructed; requires explicit selection and verified labels; "
                               "group feature twins and exclude all known OOD twins before fitting",
            },
            "source_provenance": {k: v for k, v in source_manifest.items() if k != "sources"},
        }
        with (output / "audit.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write("\n")
        return report
    finally:
        connection.close()
