"""Inventory CSV members in a local dataset ZIP without extracting them."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory(archive):
    with ZipFile(archive) as source:
        members = [member for member in source.infolist()
                   if not member.is_dir() and member.filename.lower().endswith(".csv")]
    names = [member.filename for member in members]
    if len(names) != len(set(names)):
        raise ValueError("Archive contains duplicate CSV member names")
    entries = []
    for member in sorted(members, key=lambda item: item.filename):
        path = Path(member.filename)
        entries.append({
            "member": member.filename,
            "folder": path.parent.name,
            "compressed_bytes": member.compress_size,
            "uncompressed_bytes": member.file_size,
            "crc32": f"{member.CRC:08x}",
        })
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if args.output.exists():
        parser.error("output already exists; choose a new path")
    if args.archive.resolve() == args.output.resolve():
        parser.error("output must differ from the archive")
    entries = inventory(args.archive)
    report = {
        "archive_name": args.archive.name,
        "archive_size_bytes": args.archive.stat().st_size,
        "archive_sha256": sha256_file(args.archive),
        "csv_count": len(entries),
        "folder_counts": dict(sorted(Counter(row["folder"] for row in entries).items())),
        "csv_members": entries,
        "limitations": [
            "ZIP central-directory metadata only; member contents and schemas not verified.",
            "Folder names are candidates, not verified row labels or capture groups.",
        ],
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(f"Inventoried {len(entries)} CSV members in {args.output}")


if __name__ == "__main__":
    main()
