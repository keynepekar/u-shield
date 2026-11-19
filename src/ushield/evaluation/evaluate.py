"""Recompute policy metrics from exported predictions, joined to truth by ID."""

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from .metrics import DECISIONS, risk_coverage_curve, selective_metrics

REQUIRED = ("model", "policy", "evaluation", "record_id", "probability", "decision")


def truth_by_id(split_manifest):
    """Binary truth for every included record, from the split manifest."""
    metadata = split_manifest.get("record_metadata")
    if not isinstance(metadata, dict) or not metadata:
        raise ValueError("split manifest must record per-record metadata")
    truths = {}
    for record_id, row in metadata.items():
        label = row.get("label") if isinstance(row, dict) else None
        if type(label) is not int or label not in (0, 1):
            raise ValueError(f"invalid label for {record_id!r}")
        truths[record_id] = label
    return truths


def evaluation_ids(split_manifest, truths=None):
    """``id`` is id_test; ``ood`` is ood_attack plus the reused id_test benign rows."""
    truths = truth_by_id(split_manifest) if truths is None else truths
    membership = split_manifest["membership"]
    id_test = set(membership["id_test"])
    return {"id": id_test,
            "ood": {rid for rid in id_test if truths[rid] == 0} | set(membership["ood_attack"])}


def partition_by_id(split_manifest):
    return {rid: partition for partition, ids in split_manifest["membership"].items()
            for rid in ids}


def evaluate_predictions(rows, truths, *, allowed_ids=None, partitions=None):
    """Return ``{model: {policy: {evaluation: selective_metrics}}}``.

    Rejects missing fields, duplicate ``(model, policy, evaluation, record_id)``
    keys, unknown IDs, truth disagreements and non-finite or out-of-range
    probabilities. Within a model and evaluation, every policy must cover the
    same record IDs with the same calibrated probability.
    """
    groups = defaultdict(dict)
    for line, row in enumerate(rows, start=1):
        if any(row.get(field) in (None, "") for field in REQUIRED):
            raise ValueError(f"prediction {line}: missing required field")
        key = (row["model"], row["policy"], row["evaluation"])
        record_id = row["record_id"]
        if record_id in groups[key]:
            raise ValueError(f"prediction {line}: duplicate key {(*key, record_id)}")
        if record_id not in truths:
            raise ValueError(f"prediction {line}: unknown record_id {record_id!r}")
        if allowed_ids is not None and record_id not in allowed_ids.get(row["evaluation"], ()):
            raise ValueError(f"prediction {line}: {record_id!r} is outside evaluation "
                             f"{row['evaluation']!r}")
        if row.get("truth") not in (None, "") and str(row["truth"]) != str(truths[record_id]):
            raise ValueError(f"prediction {line}: truth differs from the split manifest")
        if (partitions is not None and row.get("split") not in (None, "")
                and row["split"] != partitions.get(record_id)):
            raise ValueError(f"prediction {line}: split differs from the split manifest")
        probability = float(row["probability"])
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError(f"prediction {line}: probability must be finite and in [0, 1]")
        if row["decision"] not in DECISIONS:
            raise ValueError(f"prediction {line}: unknown decision {row['decision']!r}")
        groups[key][record_id] = (probability, row["decision"])

    reference = {}
    for (model, policy, evaluation), records in groups.items():
        scores = {rid: probability for rid, (probability, _) in records.items()}
        expected = reference.setdefault((model, evaluation), scores)
        if expected != scores:
            raise ValueError(f"{model}/{evaluation}: policy {policy!r} differs in record IDs "
                             "or calibrated scores from another policy")

    results = {}
    for (model, policy, evaluation), records in sorted(groups.items()):
        ids = sorted(records)
        results.setdefault(model, {}).setdefault(policy, {})[evaluation] = selective_metrics(
            [truths[rid] for rid in ids], [records[rid][1] for rid in ids])
    return results


def curves_from_predictions(rows, truths):
    """Risk-coverage points for every policy row set that exports a rejection score."""
    grouped = defaultdict(list)
    for row in rows:
        if row.get("rejection_score") not in (None, "") and row.get("base_decision"):
            grouped[(row["model"], row["policy"], row["evaluation"])].append(row)
    output = []
    for (model, policy, evaluation), group in sorted(grouped.items()):
        points = risk_coverage_curve([truths[r["record_id"]] for r in group],
                                     [r["base_decision"] for r in group],
                                     [r["rejection_score"] for r in group])
        output.extend({"model": model, "policy": policy, "evaluation": evaluation, **point}
                      for point in points)
    return output


def load_run(directory):
    """Read a linked run: manifest, verified split manifest and prediction rows."""
    from ushield.replay import _manifest, _split_manifest

    directory = Path(directory)
    manifest = _manifest(directory)
    split = _split_manifest(directory, manifest)
    if split is None:
        raise ValueError("evaluation requires a run with a linked split manifest")
    with (directory / "predictions.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or ()
        if len(set(fields)) != len(fields):
            raise ValueError("predictions.csv has duplicate column names")
        missing = set(REQUIRED) - set(fields)
        if missing:
            raise ValueError(f"predictions.csv is missing columns: {', '.join(sorted(missing))}")
        rows = []
        metadata = split["record_metadata"]
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"predictions.csv line {reader.line_num}: unexpected column count")
            record = metadata.get(row["record_id"])
            if record is not None and "subtype" in row and row["subtype"] != record["subtype"]:
                raise ValueError(f"predictions.csv line {reader.line_num}: subtype differs "
                                 "from the split manifest")
            rows.append(row)
    return manifest, split, rows


def recompute(directory):
    manifest, split, rows = load_run(directory)
    truths = truth_by_id(split)
    allowed = evaluation_ids(split, truths)
    results = evaluate_predictions(rows, truths, allowed_ids=allowed,
                                   partitions=partition_by_id(split))
    if set(results) != set(manifest["frozen_policies"]):
        raise ValueError("prediction models differ from the run manifest")
    for model, policies in results.items():
        if set(policies) != set(manifest["policies"]):
            raise ValueError(f"{model}: prediction policies differ from the run manifest")
        for policy, evaluations in policies.items():
            if set(evaluations) != set(allowed):
                raise ValueError(f"{model}/{policy}: missing prediction evaluations")
            for evaluation, metrics in evaluations.items():
                expected = len(allowed[evaluation])
                if metrics["counts"]["total"] != expected:
                    raise ValueError(f"{model}/{policy}/{evaluation}: expected {expected} predictions")
    return manifest, results


def format_table(results):
    def show(value):
        return "n/a" if value is None else f"{value:.3f}"
    header = ("model", "policy", "eval", "n", "benign", "attacks", "coverage", "sel_risk",
              "benign_fpr", "recall", "abst_benign", "abst_attack")
    lines = ["  ".join(header)]
    for model, policies in results.items():
        for policy, evaluations in policies.items():
            for evaluation, m in sorted(evaluations.items()):
                c, r = m["counts"], m["rates"]
                lines.append("  ".join((
                    model, policy, evaluation, str(c["total"]), str(c["benign"]),
                    str(c["attacks"]), show(r["coverage"]), show(r["selective_risk"]),
                    show(r["benign_fpr"]), show(r["attack_recall"]),
                    show(r["benign_abstention_rate"]), show(r["attack_abstention_rate"]))))
    return "\n".join(lines)


def metrics_document(manifest, results):
    return {"schema_version": 1, "data_mode": manifest["data_mode"],
            "source": "recomputed from predictions.csv joined to split_manifest.json by record_id",
            "results": results}


def write_curves(path, curves):
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=("model", "policy", "evaluation", "threshold",
                                                    "accepted", "coverage", "selective_risk",
                                                    "accepted_errors", "generalized_risk"))
        writer.writeheader()
        writer.writerows(curves)


def check_metrics_file(directory, results):
    """Fail if a stored metrics.json differs from the recomputation."""
    stored = json.loads((Path(directory) / "metrics.json").read_text(encoding="utf-8"))
    if stored.get("results") != json.loads(json.dumps(results)):
        raise ValueError("metrics.json differs from metrics recomputed from predictions.csv")
