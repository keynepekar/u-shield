"""Load paired review cohorts and verify their frozen policy decisions."""

import hashlib
import json
from collections import defaultdict

from .evaluate import (check_metrics_file, evaluate_predictions, evaluation_ids, load_run,
                       partition_by_id, truth_by_id)
from .policies import apply_rejection, binary_decisions

FLAG_POLICIES = ("margin", "sl_support")
BASELINE = "no_rejection"


def verified_review_cohorts(directory):
    """Return run metadata and aggregate metrics with an iterator over verified cohorts."""
    manifest, split, rows = load_run(directory)
    truths = truth_by_id(split)
    expected = evaluation_ids(split, truths)
    metrics = evaluate_predictions(rows, truths, allowed_ids=expected,
                                   partitions=partition_by_id(split))
    check_metrics_file(directory, metrics)

    frozen = manifest["frozen_policies"]
    fingerprint = hashlib.sha256(json.dumps(frozen, sort_keys=True, allow_nan=False)
                                 .encode("utf-8")).hexdigest()
    if fingerprint != manifest["frozen_policies_sha256"] or set(frozen) != set(metrics):
        raise ValueError("frozen policy digest or model set differs from the manifest")

    groups = defaultdict(dict)
    for row in rows:
        if row["policy"] in (BASELINE, *FLAG_POLICIES):
            groups[row["model"], row["evaluation"], row["policy"]][row["record_id"]] = row

    def cohorts():
        for model, settings in sorted(frozen.items()):
            for evaluation, records in sorted(expected.items()):
                ids = sorted(records)
                baseline = groups[model, evaluation, BASELINE]
                if baseline.keys() != records:
                    raise ValueError(f"{model}/{evaluation}: incomplete binary baseline")
                verdicts = [baseline[rid]["decision"] for rid in ids]
                probabilities = [baseline[rid]["probability"] for rid in ids]
                if verdicts != binary_decisions(probabilities, settings["attack_threshold"]):
                    raise ValueError(f"{model}/{evaluation}: verdicts differ from the frozen attack threshold")
                decisions, scores = {}, {}
                for policy in FLAG_POLICIES:
                    label = f"{model}/{evaluation}/{policy}"
                    recorded = groups[model, evaluation, policy]
                    if recorded.keys() != records:
                        raise ValueError(f"{label}: incomplete rejection predictions")
                    if verdicts != [recorded[rid]["base_decision"] for rid in ids]:
                        raise ValueError(f"{label}: unpaired binary verdicts")
                    threshold = settings["policies"][policy]["threshold"]
                    scores[policy] = [recorded[rid]["rejection_score"] for rid in ids]
                    decisions[policy] = apply_rejection(verdicts, scores[policy], threshold)
                    if decisions[policy] != [recorded[rid]["decision"] for rid in ids]:
                        raise ValueError(f"{label}: decisions differ from frozen rejection")
                yield (model, evaluation, ids, [truths[rid] for rid in ids],
                       probabilities, verdicts, decisions, scores)

    return manifest, split, metrics, cohorts()
