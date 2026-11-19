"""Local paired training experiment on the checked 68-file CICIoT2023 cohort."""
import csv
import hashlib
import json
import sys
from pathlib import Path

from score_diagnostics import score_metrics
from ushield.compiled_support import CdistSupport
from ushield.data import sample_csv
from ushield.data.audit import ARCHIVE_SHA256, label_consistency, resolve_source_path
from ushield.data.paired import build_paired_split
from ushield.evaluation.evaluate import (
    check_metrics_file, evaluate_predictions, evaluation_ids, partition_by_id, truth_by_id,
)
from ushield.evaluation.run import run_policies

SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 42
PER_FILE = 1000


def read_sample(raw):
    observed = json.loads((raw / "pilot_sources_observed.json").read_text(encoding="utf-8"))
    if observed["archive_sha256"] != ARCHIVE_SHA256 or len(observed["sources"]) != 68:
        raise ValueError("expected the checked 68-file archive selection")
    records_by_subtype, sources, schema = {}, [], None
    for source in observed["sources"]:
        rows, meta = sample_csv(
            resolve_source_path(raw, source["path"]), source=source["path"],
            label=source["label"], subtype=source["subtype"], size=PER_FILE, seed=SEED,
            expected_schema=schema, expected_sha256=source["sha256"],
        )
        schema = meta["feature_schema"]
        records_by_subtype.setdefault(source["subtype"], []).extend(rows)
        sources.append({**source, "label_verified": True,
                        "label_evidence": "Checked archive folder and protocol indicators"})
        print(f"sample {len(sources)}/68", flush=True)
    label_consistency(records_by_subtype, schema)
    return [row for rows in records_by_subtype.values() for row in rows], sources, schema


def fit_arm(arm, rows, plan, fingerprint, directory):
    partitions = {}
    metadata = {}
    for partition, records in rows.items():
        partitions[partition] = [
            {"id": r.record_id, "x": r.features, "y": r.label, "subtype": r.subtype}
            for r in records
        ]
        metadata.update({
            r.record_id: {"label": r.label, "subtype": r.subtype,
                          "source": r.source, "group_id": r.group_id}
            for r in records
        })
    manifest = {name: plan[name] for name in (
        "schema_version", "data_mode", "seed", "feature_schema", "feature_schema_sha256",
        "group_strategy", "held_out_subtype", "sources", "limitations", "ood_benign_reference",
    )}
    manifest.update(membership=plan["membership"][arm], record_metadata=metadata)
    run_policies(
        partitions, manifest, seed=SEED, output=directory, data_mode=plan["data_mode"],
        description="Exploratory paired experiment with a common target test",
        extra_manifest={"paired_arm": arm, "paired_plan_sha256": fingerprint},
        hist_gradient_boosting=True, profile=True, support=CdistSupport(neighbors=5),
        log=lambda message: print(f"{arm} {message}", flush=True),
    )
    with (directory / "predictions.csv").open(newline="", encoding="utf-8") as stream:
        predictions = list(csv.DictReader(stream))
    truths = truth_by_id(manifest)
    expected = evaluation_ids(manifest, truths)
    metrics = evaluate_predictions(predictions, truths, allowed_ids=expected,
                                   partitions=partition_by_id(manifest))
    check_metrics_file(directory, metrics)
    scores = {}
    for evaluation, ids in expected.items():
        for model in metrics:
            records = {row["record_id"]: row for row in predictions
                       if row["model"] == model and row["evaluation"] == evaluation
                       and row["policy"] == "no_rejection"}
            if records.keys() != ids:
                raise ValueError("incomplete test scores")
            order = sorted(ids)
            scores.setdefault(model, {})[evaluation] = score_metrics(
                [float(records[rid]["probability"]) for rid in order],
                [truths[rid] for rid in order],
            )
    return {"metrics": metrics, "scores": scores}


def main():
    records, sources, schema = read_sample(Path(sys.argv[1]))
    for subtype in ("ICMP", "SYN", "UDP"):
        arms, plan = build_paired_split(
            records, feature_schema=schema, held_out_subtype=subtype, seed=SEED,
            strategy="exploratory_file_disjoint", data_mode="measured_public_dataset",
            sources=sources,
        )
        directory = Path(subtype)
        directory.mkdir()
        plan_bytes = json.dumps(plan, indent=2, allow_nan=False).encode()
        (directory / "plan.json").write_bytes(plan_bytes)
        fingerprint = hashlib.sha256(plan_bytes).hexdigest()
        comparison = {"target": subtype, "seed": SEED, "source_files": len(sources),
                      "exposure": plan["exposure"], "paired_plan_sha256": fingerprint, "arms": {}}
        for arm, rows in arms.items():
            comparison["arms"][arm] = fit_arm(arm, rows, plan, fingerprint, directory / arm)
        (directory / "comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")
        print(f"COMPLETE {subtype} replacements={plan['exposure']['replacements']}", flush=True)


if __name__ == "__main__":
    main()
