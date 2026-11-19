"""Offline fixture, bounded pilot extraction and numeric CSV audit."""

import argparse
import json
from pathlib import Path

from .audit import audit_csvs, prepare_pilot
from .core import write_fixture
from .paired import write_paired_fixture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fixture = commands.add_parser("fixture", help="generate synthetic records and split manifest")
    fixture.add_argument("--output", type=Path, required=True)
    fixture.add_argument("--seed", type=int, default=42)
    paired = commands.add_parser("paired-fixture", help="plan a paired synthetic split without fitting")
    paired.add_argument("--output", type=Path, required=True, help="new JSON file")
    paired.add_argument("--seed", type=int, default=42)
    prepare = commands.add_parser("prepare-pilot", help="verify trusted archive and extract pilot CSVs")
    prepare.add_argument("--archive", type=Path, required=True)
    prepare.add_argument("--raw-root", type=Path, required=True)
    prepare.add_argument("--all-files", action="store_true", help="use all four pilot folders")
    audit = commands.add_parser("audit", help="audit checksummed local sources without fitting")
    audit.add_argument("--raw-root", type=Path, required=True)
    audit.add_argument("--sources", type=Path, required=True)
    audit.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "fixture":
            manifest = write_fixture(args.output, args.seed)
            print("synthetic_smoke_test", manifest["counts"], manifest["exclusion_counts"])
        elif args.command == "paired-fixture":
            manifest = write_paired_fixture(args.output, args.seed)
            print("synthetic_smoke_test", "paired_split_plan", manifest["exposure"])
        elif args.command == "prepare-pilot":
            manifest = prepare_pilot(args.archive, args.raw_root, all_files=args.all_files)
            print(f"Prepared {len(manifest['sources'])} members; candidate labels, unverified captures")
        else:
            manifest = json.loads(args.sources.read_text(encoding="utf-8"))
            report = audit_csvs(args.raw_root, manifest, args.output)
            print(f"Input audit only: {report['rows']} rows, {report['invalid_rows']} invalid; "
                  "public performance: not yet measured")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
