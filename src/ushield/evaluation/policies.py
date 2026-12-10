"""Validation-frozen decision and rejection thresholds (standard library only).

Every rejection policy shares the calibrated score and the binary decision of
its model; policies differ only in which rows they withhold. A rejection score
is ordered so that larger values are withheld first, and a row is accepted
when ``score <= threshold``. Thresholds are fitted on known validation rows
only and frozen before any test row is scored.
"""

import math
from bisect import bisect_left

POLICIES = ("no_rejection", "margin", "sl_fixed_evidence", "sl_support", "support_distance")
TIE_RULE = "accept entire boundary tie: rejection_score <= threshold"
ATTACK_THRESHOLD_RULE = ("maximize validation balanced accuracy over 0.5 and midpoints of "
                         "distinct validation probabilities; ties closest to 0.5, then lower")


def _finite(values, name):
    values = [float(v) for v in values]
    if not values:
        raise ValueError(f"{name} requires at least one value")
    if not all(math.isfinite(v) for v in values):
        raise ValueError(f"{name} must be finite")
    return values


def _probabilities(values):
    values = _finite(values, "probabilities")
    if any(not 0 <= v <= 1 for v in values):
        raise ValueError("probabilities must be in [0, 1]")
    return values


def binary_decisions(probabilities, attack_threshold):
    """ATTACK when the calibrated attack probability reaches the threshold."""
    threshold = _probabilities([attack_threshold])[0]
    return ["ATTACK" if p >= threshold else "BENIGN" for p in _probabilities(probabilities)]


def select_attack_threshold(probabilities, truths, *, default=0.5):
    """Fix the operating threshold on known validation rows.

    Balanced accuracy is compared with exact integer arithmetic. The rule is
    deterministic and recorded as ``ATTACK_THRESHOLD_RULE``.
    """
    probabilities = _probabilities(probabilities)
    truths = list(truths)
    if len(truths) != len(probabilities) or any(type(t) is not int or t not in (0, 1)
                                                for t in truths):
        raise ValueError("one binary integer truth is required per probability")
    benign = sorted(p for p, t in zip(probabilities, truths) if t == 0)
    attacks = sorted(p for p, t in zip(probabilities, truths) if t == 1)
    if not benign or not attacks:
        raise ValueError("threshold selection requires both classes on validation")
    distinct = sorted(set(probabilities))
    candidates = {float(default)} | {(a + b) / 2 for a, b in zip(distinct, distinct[1:])}

    def key(threshold):
        true_positive = len(attacks) - bisect_left(attacks, threshold)
        true_negative = bisect_left(benign, threshold)
        # Balanced accuracy times |benign| * |attacks|, exact in integers.
        score = true_positive * len(benign) + true_negative * len(attacks)
        return score, -abs(threshold - default), -threshold

    best = max(sorted(candidates), key=key)
    score = key(best)[0]
    return {"attack_threshold": best, "rule": ATTACK_THRESHOLD_RULE,
            "validation_balanced_accuracy": score / (2 * len(benign) * len(attacks)),
            "candidates": len(candidates)}


def margin_rejection_scores(probabilities, attack_threshold):
    """Negative distance to the operating threshold: the closest rows go first."""
    threshold = _probabilities([attack_threshold])[0]
    return [-abs(p - threshold) for p in _probabilities(probabilities)]


def sl_uncertainty_log_odds(log_evidence, *, prior_weight=2.0):
    """Rank rows by ``log(u / (1 - u)) = log(W) - log(N)`` for rejection.

    The SL uncertainty mass is ``u = W / (N + W)``; its log-odds is a strictly
    increasing function of ``u``, so thresholds select the same rows as a
    threshold on exact ``u``. Two floating-point failures are avoided:

    - through ``opinion_from_probability``, ``u`` differs by a few ulps between
      probabilities (``N*p + N*(1-p) != N``), splitting a fixed-evidence tie;
    - with ``N = N_max * exp(-d / scale)``, ``u`` rounds to exactly 1.0 once
      ``d / scale`` is a few dozen, so distinct supports collapse into one tie.

    Pass ``log(N)`` directly, e.g. ``log(N_max) - d / scale`` for support.
    """
    log_evidence = _finite(log_evidence, "log evidence")
    prior_weight = _finite([prior_weight], "prior_weight")[0]
    if prior_weight <= 0:
        raise ValueError("prior weight must be positive")
    return [math.log(prior_weight) - value for value in log_evidence]


def fit_rejection_threshold(scores, target_coverage):
    """Smallest threshold whose accepted set reaches the validation target.

    The whole boundary tie is accepted, so actual coverage can exceed the
    target; it is returned and must be recorded with the threshold.
    """
    scores = _finite(scores, "rejection scores")
    target = float(target_coverage)
    if not math.isfinite(target) or not 0 < target <= 1:
        raise ValueError("target coverage must be in (0, 1]")
    ordered = sorted(scores)
    # Round before ceil so that e.g. 0.9 * 10 is not pushed to 10 by float error.
    needed = max(1, math.ceil(round(target * len(ordered), 9)))
    threshold = ordered[needed - 1]
    accepted = sum(s <= threshold for s in ordered)
    return {"threshold": threshold, "target_coverage": target,
            "actual_coverage": accepted / len(ordered), "accepted": accepted,
            "total": len(ordered), "boundary_tie": sum(s == threshold for s in ordered),
            "tie_rule": TIE_RULE}


def apply_rejection(decisions, scores, threshold):
    """Withhold rows whose score exceeds the frozen threshold."""
    decisions = list(decisions)
    if any(d not in ("BENIGN", "ATTACK") for d in decisions):
        raise ValueError("rejection applies to binary BENIGN/ATTACK decisions")
    scores = _finite(scores, "rejection scores") if decisions else list(scores)
    threshold = _finite([threshold], "threshold")[0]
    if len(scores) != len(decisions):
        raise ValueError("one rejection score is required per decision")
    return ["ABSTAIN" if s > threshold else d for d, s in zip(decisions, scores)]


def fit_support_budget(scores, truths, decisions, *, alert_pct, benign_pct):
    """Choose the most selective observed cutoff within two validation budgets."""
    scores = _finite(scores, "rejection scores")
    truths, decisions = list(truths), list(decisions)
    if (len(truths) != len(scores) or len(decisions) != len(scores)
            or any(type(y) is not int or y not in (0, 1) for y in truths)
            or any(d not in ("ATTACK", "BENIGN") for d in decisions)):
        raise ValueError("support budget requires one binary truth and verdict per score")
    if any(type(pct) is not int or not 0 <= pct <= 100 for pct in (alert_pct, benign_pct)):
        raise ValueError("support budgets must be integer percentages in [0, 100]")

    populations = {
        "correct_alerts": (alert_pct, [s for s, y, d in zip(scores, truths, decisions)
                                       if y == 1 and d == "ATTACK"]),
        "benign": (benign_pct, [s for s, y in zip(scores, truths) if y == 0]),
    }
    threshold = min(scores)
    for name, (pct, values) in populations.items():
        if not values:
            raise ValueError(f"support budget requires {name} on validation")
        required = len(values) - (len(values) * pct // 100)
        if required:
            threshold = max(threshold, sorted(values)[required - 1])

    accepted = sum(s <= threshold for s in scores)
    return {
        "threshold": threshold, "accepted": accepted, "total": len(scores),
        "actual_coverage": accepted / len(scores), "boundary_tie": scores.count(threshold),
        "tie_rule": TIE_RULE,
        "validation_budget": {
            name: {"max_pct": pct, "total": len(values),
                   "max_count": len(values) * pct // 100,
                   "withheld": sum(s > threshold for s in values)}
            for name, (pct, values) in populations.items()
        },
    }
