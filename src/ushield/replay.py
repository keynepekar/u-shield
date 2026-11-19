"""Display recorded U-SHIELD predictions offline."""

import argparse
import csv
import json
import hashlib
import math
from pathlib import Path

from ushield.data.core import PARTITIONS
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


def _membership_ids(membership):
    if not isinstance(membership, dict) or set(membership) != set(PARTITIONS):
        raise ValueError("split must declare all five partitions")
    seen = set()
    for ids in membership.values():
        if (not isinstance(ids, list) or not ids
                or any(not isinstance(rid, str) or not rid for rid in ids)
                or len(set(ids)) != len(ids) or seen.intersection(ids)):
            raise ValueError("invalid or overlapping split membership")
        seen.update(ids)
    return seen


def _paired_exposure(directory, manifest, split):
    arm = manifest.get("paired_arm")
    if arm not in ("held_out", "exposed") or not manifest.get("paired_plan_sha256"):
        raise ValueError("paired run requires a declared arm and plan digest")
    plan_path = directory.parent / "plan.json"
    raw = plan_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest["paired_plan_sha256"]:
        raise ValueError("paired plan SHA-256 mismatch")
    plan = json.loads(raw)
    if (not isinstance(plan, dict) or plan.get("schema_version") != 1
            or plan.get("artifact") != "paired_split_plan"):
        raise ValueError("unsupported paired split plan")
    fields = ("data_mode", "seed", "feature_schema", "feature_schema_sha256",
              "held_out_subtype", "group_strategy", "sources")
    if any(plan.get(field) != split.get(field) for field in fields):
        raise ValueError("paired plan and split provenance disagree")
    arms = plan.get("membership")
    if not isinstance(arms, dict) or set(arms) != {"held_out", "exposed"}:
        raise ValueError("paired plan must declare both arms")
    if arms[arm] != split["membership"]:
        raise ValueError("run and paired plan membership disagree")
    _membership_ids(arms["held_out" if arm == "exposed" else "exposed"])
    held, exposed = arms["held_out"], arms["exposed"]
    if any(held[name] != exposed[name] for name in PARTITIONS[1:]):
        raise ValueError("paired plan must share calibration, validation and test membership")
    added = set(exposed["train"]) - set(held["train"])
    budget = plan.get("exposure")
    if not isinstance(budget, dict):
        raise ValueError("paired plan must declare its exposure budget")
    attacks = budget.get("reference_train_attacks")
    replacements = budget.get("replacements")
    if (len(held["train"]) != len(exposed["train"])
            or type(attacks) is not int or not 0 < len(added) <= attacks // 4
            or type(replacements) is not int or replacements != len(added)):
        raise ValueError("paired plan violates its train budget")
    return (added if arm == "exposed" else set()), attacks


def _split_manifest(directory, manifest):
    """Check linked v1 runs; retain compatibility with the original smoke artifacts."""
    paired = "paired_arm" in manifest or "paired_plan_sha256" in manifest
    if "schema_version" not in manifest and "split_manifest_sha256" not in manifest:
        if paired:
            raise ValueError("paired run requires a linked split manifest")
        return None
    if manifest.get("schema_version") != 1:
        raise ValueError("unsupported run schema_version")
    raw = (directory / "split_manifest.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest.get("split_manifest_sha256"):
        raise ValueError("split manifest SHA-256 mismatch")
    split = json.loads(raw)
    if not isinstance(split, dict) or split.get("schema_version") != 1:
        raise ValueError("unsupported split schema_version")
    if any(split.get(k) != manifest.get(k) for k in ("data_mode", "seed", "feature_schema")):
        raise ValueError("run and split provenance disagree")
    membership = split.get("membership")
    seen = _membership_ids(membership)
    if manifest.get("split_ids") != membership:
        raise ValueError("run and split membership disagree")
    metadata = split.get("record_metadata")
    if not isinstance(metadata, dict) or set(metadata) != seen:
        raise ValueError("split must record metadata for every included ID")
    exposure_ids, attack_budget = _paired_exposure(directory, manifest, split) if paired else (set(), None)
    for partition, ids in membership.items():
        labels = set()
        for rid in ids:
            row = metadata[rid]
            if (not isinstance(row, dict) or type(row.get("label")) is not int
                    or row["label"] not in (0, 1) or not row.get("subtype")):
                raise ValueError("invalid record metadata")
            target_expected = partition == "ood_attack" or rid in exposure_ids
            if ((row["subtype"] == split.get("held_out_subtype")) != target_expected
                    or (target_expected and row["label"] != 1)):
                raise ValueError("held-out subtype isolation violated")
            labels.add(row["label"])
        if partition != "ood_attack" and labels != {0, 1}:
            raise ValueError("known partitions require both classes")
    if paired and sum(metadata[rid]["label"] for rid in membership["train"]) != attack_budget:
        raise ValueError("paired run differs from the train class budget")
    return split


def _read_rows(directory, filters, limit, split=None):
    selected = []
    seen = set()
    allowed_evaluations = None
    if split is not None:
        membership, metadata = split["membership"], split["record_metadata"]
        known_test = set(membership["id_test"])
        allowed_evaluations = {
            "id": known_test,
            "ood": {rid for rid in known_test if metadata[rid]["label"] == 0}
                   | set(membership["ood_attack"]),
        }
    with (directory / "predictions.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if len(set(reader.fieldnames or ())) != len(reader.fieldnames or ()):
            raise ValueError("predictions.csv has duplicate column names")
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
                if split is not None:
                    if row["record_id"] not in allowed_evaluations[row["evaluation"]]:
                        raise ValueError("record_id is not in the declared evaluation partition")
                    expected = metadata[row["record_id"]]
                    if row.get("truth") != str(expected["label"]) or row.get("subtype") != expected["subtype"]:
                        raise ValueError("prediction truth/subtype differs from split metadata")
                if row.get("truth") not in (None, "", "0", "1"):
                    raise ValueError("truth must be a binary label")
                probability = float(row["probability"])
                if not 0 <= probability <= 1:
                    raise ValueError("probability must be in [0, 1]")
                if row.get("support") and not 0 <= float(row["support"]) <= 1:
                    raise ValueError("support must be finite and in [0, 1]")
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
        split = _split_manifest(args.run_directory, manifest)
        rows = _read_rows(args.run_directory, filters, args.limit, split)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))

    print("OFFLINE DATASET REPLAY")
    print(f"mode={manifest['data_mode']} commit={manifest['git_commit']} seed={manifest['seed']}")
    if "paired_arm" in manifest:
        print(f"paired_arm={manifest['paired_arm']} ood=shared_target_test")
    print("split_integrity=verified" if split is not None else
          "split_integrity=unlinked legacy artifact; membership not checked")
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
