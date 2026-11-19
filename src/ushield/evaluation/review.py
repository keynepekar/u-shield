"""Measure an advisory review queue while keeping every binary verdict issued."""

import hashlib
import math
from bisect import bisect_left, bisect_right

from .metrics import selective_metrics


def _binary_metrics(truths, decisions):
    if any(verdict not in ("BENIGN", "ATTACK") for verdict in decisions):
        raise ValueError("review requires binary verdicts")
    return selective_metrics(truths, decisions)


def _queue_report(truths, decisions, mask, counts):
    def rate(numerator, denominator, population):
        return {"count": numerator, "denominator": denominator,
                "rate": numerator / denominator if denominator else None,
                "undefined_reason": None if denominator else f"no {population}"}

    reviewed = selective_metrics(
        truths, [verdict if flag else "ABSTAIN" for verdict, flag in zip(decisions, mask)]
    )["counts"]
    n, errors = reviewed["accepted"], reviewed["accepted_errors"]
    reviewed_attacks = reviewed["detected_attacks"] + reviewed["missed_attacks"]
    return {
        "rows_in_review": rate(n, counts["total"], "rows"),
        "benign_in_review": rate(n - reviewed_attacks, counts["benign"], "benign rows"),
        "attacks_in_review": rate(reviewed_attacks, counts["attacks"], "attack rows"),
        "correct_alerts_in_review": rate(reviewed["detected_attacks"], counts["detected_attacks"],
                                         "correct alerts"),
        "false_alerts_in_review": rate(reviewed["false_alerts"], counts["false_alerts"],
                                       "false alerts"),
        "missed_attacks_in_review": rate(reviewed["missed_attacks"], counts["missed_attacks"],
                                         "missed attacks"),
        "review_error_yield": rate(errors, n, "reviewed rows"),
        "errors_routed_to_review": rate(errors, counts["accepted_errors"], "binary errors"),
        "errors_outside_review": counts["accepted_errors"] - errors,
    }


def review_report(truths, decisions, flags):
    """Count what enters review, using labels only for retrospective measurement."""
    truths, decisions, flags = list(truths), list(decisions), list(flags)
    if len(flags) != len(decisions) or any(type(flag) is not bool for flag in flags):
        raise ValueError("review requires one boolean flag per verdict")
    baseline = _binary_metrics(truths, decisions)
    counts = baseline["counts"]
    benign_only = (flag and verdict == "BENIGN" for flag, verdict in zip(flags, decisions))
    return {
        "issued_verdict_metrics": baseline,
        "routes": {
            "all_flagged": _queue_report(truths, decisions, flags, counts),
            "predicted_benign_only": _queue_report(truths, decisions, benign_only, counts),
        },
    }


def _review_ids(record_ids, verdicts):
    ids = list(record_ids)
    if (len(ids) != len(verdicts) or any(not isinstance(rid, str) or not rid for rid in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("review ranks require one unique record ID per verdict")
    return ids


def _boundary(ranked, negative_scores, used, positives):
    cutoff = negative_scores[used - 1]
    start = bisect_left(negative_scores, cutoff)
    stop = bisect_right(negative_scores, cutoff)
    ties, taken = stop - start, used - start
    above = sum(positives[i] for i in ranked[:start])
    tied = sum(positives[i] for i in ranked[start:stop])
    return ties, taken, above + max(0, taken - (ties - tied)), above + min(taken, tied)


def review_at_capacity(truths, decisions, record_ids, scores_by_policy, percentages):
    """Compare rank-based BENIGN queues under hard caps fixed before evaluation."""
    truths, decisions = list(truths), list(decisions)
    baseline = _binary_metrics(truths, decisions)
    ids = _review_ids(record_ids, decisions)
    percentages = tuple(percentages)
    if (not percentages or any(type(pct) is not int or not 1 <= pct <= 100 for pct in percentages)
            or len(set(percentages)) != len(percentages)):
        raise ValueError("review capacities must be distinct integer percentages in [1, 100]")
    if not scores_by_policy:
        raise ValueError("review comparison requires scores")

    total, counts = len(decisions), baseline["counts"]
    eligible = [i for i, verdict in enumerate(decisions) if verdict == "BENIGN"]
    tie_keys = {i: hashlib.sha256(ids[i].encode("utf-8")).digest() for i in eligible}
    points = {pct: {"capacity_pct": pct, "slots": total * pct // 100,
                    "eligible_benign_verdicts": len(eligible), "policies": {}}
              for pct in sorted(percentages)}
    for policy, values in sorted(scores_by_policy.items()):
        scores = [float(value) for value in values]
        if len(scores) != total or not all(math.isfinite(score) for score in scores):
            raise ValueError(f"{policy}: one finite score is required per verdict")
        ranked = sorted(eligible, key=lambda i: (-scores[i], tie_keys[i], ids[i]))
        negative_scores = [-scores[i] for i in ranked]
        for point in points.values():
            used = min(point["slots"], len(eligible))
            chosen = set(ranked[:used])
            queue = _queue_report(truths, decisions, (i in chosen for i in range(total)), counts)
            boundary = None
            if used:
                ties, taken, minimum, maximum = _boundary(ranked, negative_scores, used, truths)
                boundary = {
                    "size": ties, "reviewed": taken,
                    "min_missed_attacks_in_review": minimum,
                    "max_missed_attacks_in_review": maximum,
                }
            point["policies"][policy] = {"queue": queue, "boundary_tie": boundary}
    return list(points.values())


def review_abstentions_at_capacity(truths, verdicts, record_ids, probabilities, decisions_by_policy,
                                  slots):
    """Compare withheld verdicts at the same actual number of review slots."""
    truths, verdicts = list(truths), list(verdicts)
    counts = _binary_metrics(truths, verdicts)["counts"]
    ids = _review_ids(record_ids, verdicts)
    scores = [float(value) for value in probabilities]
    if len(scores) != len(ids) or any(not 0 <= value <= 1 for value in scores):
        raise ValueError("abstention review requires one probability in [0, 1] per record")
    slots = tuple(slots)
    if (not slots or any(type(value) is not int or value < 1 for value in slots)
            or len(set(slots)) != len(slots)):
        raise ValueError("abstention review requires distinct positive slot counts")
    if len(decisions_by_policy) < 2:
        raise ValueError("abstention review requires at least two policies")

    correct_alerts = [label == 1 and verdict == "ATTACK" for label, verdict in zip(truths, verdicts)]
    ranked = sorted(range(len(ids)), key=lambda i: (
        -scores[i], hashlib.sha256(ids[i].encode("utf-8")).digest(), ids[i]))
    queues = {}
    for policy, values in sorted(decisions_by_policy.items()):
        decisions = list(values)
        if len(decisions) != len(ids) or any(d not in (v, "ABSTAIN") for d, v in zip(decisions, verdicts)):
            raise ValueError(f"{policy}: a policy may only withhold its binary verdict")
        eligible = [i for i in ranked if decisions[i] == "ABSTAIN"]
        queues[policy] = (eligible, [-scores[i] for i in eligible], sum(correct_alerts[i] for i in eligible))

    def summarize(queue, used):
        eligible, negative_scores, withheld = queue
        reviewed = eligible[:used]
        attacks = sum(truths[i] for i in reviewed)
        alerts = sum(correct_alerts[i] for i in reviewed)
        boundary = None
        if used:
            ties, taken, minimum, maximum = _boundary(eligible, negative_scores, used, correct_alerts)
            boundary = {"size": ties, "reviewed": taken,
                        "min_correct_alerts": minimum, "max_correct_alerts": maximum}
        return {
            "slots_used": used,
            "eligible_abstentions": len(eligible),
            "withheld_correct_alerts": withheld,
            "issued_correct_alerts": counts["detected_attacks"] - withheld,
            "correct_alerts_in_review": alerts,
            "other_attacks_in_review": attacks - alerts,
            "benign_in_review": used - attacks,
            "uniform_expected_correct_alerts": used * withheld / len(eligible) if eligible else None,
            "boundary_tie": boundary,
        }

    points = []
    smallest_queue = min(len(eligible) for eligible, _, _ in queues.values())
    for limit in sorted(slots):
        used = min(limit, smallest_queue)
        matched = {policy: summarize(queue, used) for policy, queue in queues.items()}
        at_cap = {}
        for policy, queue in queues.items():
            capped = min(limit, len(queue[0]))
            at_cap[policy] = matched[policy] if capped == used else summarize(queue, capped)
        points.append({"requested_slots": limit, "matched_slots_used": used,
                       "policies": matched, "policies_at_requested_cap": at_cap})
    return {"test_counts": counts, "points": points}
