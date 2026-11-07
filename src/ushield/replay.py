"""Display recorded U-SHIELD predictions offline."""

import argparse
import csv
import json
import math
from pathlib import Path

from ushield.opinion import BinomialOpinion

DECISIONS = ("BENIGN", "ATTACK", "ABSTAIN")
MODES = ("synthetic_smoke_test", "measured_public_dataset")
REQUIRED_COLUMNS = {"model", "evaluation", "record_id", "probability", "decision"}
OPINION_FIELDS = ("belief", "disbelief", "uncertainty", "base_rate")


def _manifest(directory):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("data_mode") not in MODES:
        raise ValueError("manifest must declare a supported data_mode")
    commit = manifest.get("git_commit")
    if not isinstance(commit, str) or not commit.strip() or type(manifest.get("seed")) is not int:
        raise ValueError("manifest must record git_commit and integer seed")
    return manifest


def _read_rows(directory, filters, limit):
    selected = []
    seen = set()
    with (directory / "predictions.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"predictions.csv is missing columns: {', '.join(sorted(missing))}")
        for row in reader:
            key = (row["model"], row.get("policy") or "", row["evaluation"], row["record_id"])
            if (None in row or any(value is None for value in row.values())
                    or not all(row[field] for field in REQUIRED_COLUMNS)
                    or row["decision"] not in DECISIONS
                    or row["evaluation"] not in ("id", "ood") or key in seen):
                raise ValueError(f"invalid or duplicate prediction at CSV line {reader.line_num}")
            seen.add(key)
            try:
                if row.get("truth") not in (None, "", "0", "1"):
                    raise ValueError("truth must be a binary label")
                probability = float(row["probability"])
                if not 0 <= probability <= 1:
                    raise ValueError("probability must be in [0, 1]")
                masses = [row.get(field) or "" for field in OPINION_FIELDS]
                opinion = BinomialOpinion(*(float(value) for value in masses)) if any(masses) else None
                if row.get("projected_probability"):
                    projection = float(row["projected_probability"])
                    if (opinion is None or not 0 <= projection <= 1
                            or not math.isclose(projection, opinion.projected_probability(),
                                                rel_tol=0, abs_tol=1e-12)):
                        raise ValueError("projected probability does not match the opinion")
            except ValueError as error:
                raise ValueError(f"predictions.csv line {reader.line_num}: {error}") from error

            if len(selected) < limit and all(row[field] == value for field, value in filters.items()):
                selected.append((row, probability, opinion))
    if not selected:
        raise ValueError("no predictions match the replay selection")
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--evaluation", choices=("id", "ood"))
    parser.add_argument("--decision", choices=DECISIONS)
    parser.add_argument("--limit", type=int, default=8)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    filters = {field: getattr(args, field) for field in ("model", "evaluation", "decision")
               if getattr(args, field) is not None}
    try:
        manifest = _manifest(args.run_directory)
        rows = _read_rows(args.run_directory, filters, args.limit)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))

    print("OFFLINE DATASET REPLAY")
    print(f"mode={manifest['data_mode']} commit={manifest['git_commit']} seed={manifest['seed']}")
    for row, probability, opinion in rows:
        policy = f" policy={row['policy']}" if row.get("policy") else ""
        print(f"{row['record_id']} model={row['model']} evaluation={row['evaluation']}{policy} "
              f"decision={row['decision']} p_attack={probability:.4f}")
        if row.get("truth") in ("0", "1"):
            truth = "ATTACK" if row["truth"] == "1" else "BENIGN"
            print(f"  truth={truth} subtype={row.get('subtype') or 'unspecified'}")
        if opinion is not None:
            print(f"  b={opinion.belief:.4f} d={opinion.disbelief:.4f} "
                  f"u={opinion.uncertainty:.4f} a={opinion.base_rate:.4f} "
                  f"projected_p={opinion.projected_probability():.4f}")


if __name__ == "__main__":
    main()
