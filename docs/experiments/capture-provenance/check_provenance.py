import csv
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote
from zipfile import ZipFile

archive_path, source_manifest, mirror, attributes, output = map(Path, sys.argv[1:])
manifest = json.loads(source_manifest.read_text(encoding="utf-8"))
with archive_path.open("rb") as stream:
    archive_hash = file_digest(stream, "sha256").hexdigest()
assert archive_hash == manifest["archive_sha256"]

mirror_rows = {}
for line in mirror.read_text(encoding="utf-8").splitlines():
    candidate = re.search(r"cicresearch\.ca/[^<]+\?file=([^<]+)", line)
    if candidate:
        name = unquote(candidate.group(1))
        if name.startswith("PCAP/") and name.endswith(".pcap"):
            mirror_rows[name] = "Downloaded</td>" in line and "Not Downloaded</td>" not in line
mirror_inventory = {line.split()[0].replace("PCAPS/", "PCAP/", 1)
                    for line in attributes.read_text(encoding="utf-8").splitlines()
                    if line.startswith("PCAPS/")}

rows = []
headers = Counter()
selected = {source["archive_member"] for source in manifest["sources"]}
folders = {name.rsplit("/", 1)[0] for name in selected}
with ZipFile(archive_path) as archive:
    members = archive.namelist()
    observed = [name for name in members if name.endswith(".csv") and name.rsplit("/", 1)[0] in folders]
    assert len(observed) == len(selected) and set(observed) == selected
    assert not any(name.lower().endswith((".pcap", ".pcapng")) for name in members)
    for source in manifest["sources"]:
        member = source["archive_member"]
        assert archive.getinfo(member).file_size == source["size_bytes"]
        with archive.open(member) as stream:
            header = tuple(next(csv.reader([stream.readline().decode("utf-8-sig")])))
        headers[header] += 1
        with archive.open(member) as stream:
            assert file_digest(stream, "sha256").hexdigest() == source["sha256"]
        candidate = "PCAP/" + source["path"].removesuffix(".csv")
        listed = candidate in mirror_rows
        archived = candidate in mirror_inventory
        if archived:
            evidence = "third_party_repository_path"
        elif listed:
            evidence = "third_party_index_only"
        else:
            evidence = "distribution_readme_and_filename_only"
        rows.append({
            "csv_archive_member": member,
            "csv_sha256": source["sha256"],
            "subtype_folder": source["path"].split("/")[0],
            "pcap_candidate": candidate,
            "candidate_evidence": evidence,
            "pcap_mirror_index_listed": str(listed).lower(),
            "pcap_mirror_index_downloaded_claim": str(mirror_rows[candidate]).lower() if listed else "",
            "original_pcap_sha256": "",
            "derivation_verified": "false",
            "capture_session_id": "",
            "capture_group_verified": "false",
        })
with (output / "CSV_PCAP_PROVENANCE.csv").open("w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
summary = {
    "archive_sha256": archive_hash,
    "archive_csv_count": sum(name.endswith(".csv") for name in members),
    "rows": len(rows),
    "subtype_evidence_counts": {folder: dict(Counter(r["candidate_evidence"] for r in rows if r["subtype_folder"] == folder))
                                for folder in sorted({r["subtype_folder"] for r in rows})},
    "schemas": [{"count": count, "columns": header} for header, count in headers.items()],
    "members_sha256_verified": len(rows),
    "derived_pairs_verified": 0,
    "capture_sessions_verified": 0,
}
(output / "provenance-verification.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))

