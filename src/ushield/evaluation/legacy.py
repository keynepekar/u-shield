"""Verify the aggregate metrics from the linked, single-policy smoke format."""

import json
import math
from collections import defaultdict
from pathlib import Path

from ushield.replay import _manifest, _read_rows, _split_manifest

from .evaluate import evaluation_ids, truth_by_id
from .metrics import selective_metrics
from .policies import apply_rejection, binary_decisions


def verify_legacy_smoke(directory):
    """Reconstruct the historical baseline and verify the recorded SL decisions."""
    directory = Path(directory)
    manifest = _manifest(directory)
    split = _split_manifest(directory, manifest)
    threshold = manifest.get("validation_uncertainty_threshold")
    if (manifest["data_mode"] != "synthetic_smoke_test" or split is None
            or "policies" in manifest or manifest.get("attack_threshold") != 0.5
            or type(threshold) not in (int, float) or not 0 <= threshold <= 1):
        raise ValueError("expected a linked legacy synthetic smoke run")

    truths = truth_by_id(split)
    expected = evaluation_ids(split, truths)
    groups = defaultdict(dict)
    for row, probability, opinion in _read_rows(directory, {}, math.inf, split):
        if "policy" in row or opinion is None:
            raise ValueError("legacy smoke predictions require one recorded opinion per row")
        groups[row["model"]].setdefault(row["evaluation"], {})[row["record_id"]] = (
            probability, opinion.uncertainty, row["decision"],
        )
    if set(groups) != {"logistic_regression", "random_forest"}:
        raise ValueError("legacy smoke predictions must contain both baseline models")

    results, historical = {}, {}
    for model, evaluations in groups.items():
        if set(evaluations) != set(expected):
            raise ValueError(f"{model}: incomplete legacy evaluations")
        results[model] = {"baseline": {}, "support_abstention": {}}
        historical[model] = {}
        for evaluation, records in evaluations.items():
            if set(records) != expected[evaluation]:
                raise ValueError(f"{model}/{evaluation}: incomplete legacy predictions")
            probabilities, uncertainties, decisions = map(list, zip(*records.values()))
            baseline = binary_decisions(probabilities, manifest["attack_threshold"])
            if decisions != apply_rejection(baseline, uncertainties, threshold):
                raise ValueError(f"{model}/{evaluation}: legacy decisions differ from recorded thresholds")
            labels = [truths[record_id] for record_id in records]
            historical[model][evaluation] = {}
            for policy, verdicts in (("baseline", baseline), ("support_abstention", decisions)):
                metrics = selective_metrics(labels, verdicts)
                results[model][policy][evaluation] = metrics
                rates = metrics["rates"]
                historical[model][evaluation][policy] = {
                    "records": metrics["counts"]["total"],
                    "coverage": rates["coverage"],
                    "selective_risk": rates["selective_risk"],
                    "benign_fpr": rates["benign_fpr"],
                    "attack_recall": rates["attack_recall"],
                    "attack_abstention": rates["attack_abstention_rate"],
                }

    stored = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
    if stored != historical:
        raise ValueError("legacy metrics.json differs from recomputed metrics")
    return manifest, results
