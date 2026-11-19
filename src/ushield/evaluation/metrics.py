"""Selective-classification metrics recomputable from exported decisions.

Standard library only. Every rate has an explicit denominator; a zero
denominator yields ``None`` plus a reason instead of a silent 0 or NaN.
"""

import math

DECISIONS = ("BENIGN", "ATTACK", "ABSTAIN")


def _check(truths, decisions):
    truths, decisions = list(truths), list(decisions)
    if not truths:
        raise ValueError("an evaluation requires at least one record")
    if len(truths) != len(decisions):
        raise ValueError("truths and decisions differ in length")
    if any(type(t) is not int or t not in (0, 1) for t in truths):
        raise ValueError("truth must be the integer 0 (benign) or 1 (DDoS)")
    unknown = {d for d in decisions if d not in DECISIONS}
    if unknown:
        raise ValueError(f"unknown decisions: {sorted(map(repr, unknown))}")
    return truths, decisions


def selective_metrics(truths, decisions):
    """Counts and rates for one model, policy and evaluation set.

    ``benign_fpr`` uses all benign records and ``attack_recall`` all attack
    records, so abstentions lower recall instead of disappearing from it.
    ``selective_risk`` is the error rate among accepted (non-abstained) rows.
    """
    truths, decisions = _check(truths, decisions)
    pairs = list(zip(truths, decisions))
    counts = {
        "total": len(pairs),
        "benign": sum(t == 0 for t, _ in pairs),
        "attacks": sum(t == 1 for t, _ in pairs),
        "accepted": sum(d != "ABSTAIN" for _, d in pairs),
        "abstained": sum(d == "ABSTAIN" for _, d in pairs),
        "accepted_errors": sum(d != "ABSTAIN" and (d == "ATTACK") != (t == 1)
                               for t, d in pairs),
        "false_alerts": sum(t == 0 and d == "ATTACK" for t, d in pairs),
        "missed_attacks": sum(t == 1 and d == "BENIGN" for t, d in pairs),
        "detected_attacks": sum(t == 1 and d == "ATTACK" for t, d in pairs),
        "benign_abstentions": sum(t == 0 and d == "ABSTAIN" for t, d in pairs),
        "attack_abstentions": sum(t == 1 and d == "ABSTAIN" for t, d in pairs),
    }
    undefined = {}

    def rate(name, numerator, denominator, reason):
        if counts[denominator] == 0:
            undefined[name] = reason
            return None
        return counts[numerator] / counts[denominator]

    rates = {
        "coverage": counts["accepted"] / counts["total"],
        "selective_risk": rate("selective_risk", "accepted_errors", "accepted",
                               "no accepted decisions (zero coverage)"),
        "benign_fpr": rate("benign_fpr", "false_alerts", "benign", "no benign records"),
        "attack_recall": rate("attack_recall", "detected_attacks", "attacks", "no attack records"),
        "benign_abstention_rate": rate("benign_abstention_rate", "benign_abstentions",
                                       "benign", "no benign records"),
        "attack_abstention_rate": rate("attack_abstention_rate", "attack_abstentions",
                                       "attacks", "no attack records"),
    }
    return {"counts": counts, "rates": rates, "undefined": undefined}


def rejection_costs(metrics, baseline_metrics):
    """Summarize a policy whose only change to paired binary decisions is abstention."""
    counts, baseline = metrics["counts"], baseline_metrics["counts"]
    correct_alerts = baseline["detected_attacks"]
    withheld = correct_alerts - counts["detected_attacks"]
    if (baseline["abstained"] or withheld < 0 or
            any(counts[key] != baseline[key] for key in ("total", "benign", "attacks"))):
        raise ValueError("rejection costs require paired predictions and a binary baseline")

    def fraction(count, denominator, reason=None):
        return {"count": count, "denominator": denominator,
                "rate": count / denominator if denominator else None,
                "undefined_reason": None if denominator else reason}

    return {
        "generalized_risk": fraction(counts["accepted_errors"], counts["total"]),
        "withheld_correct_alerts": fraction(withheld, correct_alerts,
                                            "baseline issued no correct alerts"),
        "accepted_misses": fraction(counts["missed_attacks"], counts["attacks"],
                                     "no attack records"),
        "benign_false_alerts": fraction(counts["false_alerts"], counts["benign"],
                                        "no benign records"),
        "benign_abstentions": fraction(counts["benign_abstentions"], counts["benign"],
                                       "no benign records"),
    }


def risk_coverage_curve(truths, decisions, rejection_scores):
    """Descriptive risk-coverage points from frozen binary decisions.

    Rows are accepted when ``score <= threshold``; each distinct score is one
    point, so a tie enters or leaves as a whole. Use for curves at shared
    descriptive coverage, never to tune a test threshold.
    """
    truths, decisions = _check(truths, decisions)
    if "ABSTAIN" in decisions:
        raise ValueError("curves need the binary decision before rejection")
    scores = [float(s) for s in rejection_scores]
    if len(scores) != len(truths) or not all(math.isfinite(s) for s in scores):
        raise ValueError("one finite rejection score is required per record")
    ordered = sorted(zip(scores, ((d == "ATTACK") != (t == 1) for t, d in zip(truths, decisions))))
    points, accepted, errors = [], 0, 0
    for index, (score, error) in enumerate(ordered):
        accepted += 1
        errors += error
        if index + 1 == len(ordered) or ordered[index + 1][0] != score:
            points.append({"threshold": score, "accepted": accepted,
                           "accepted_errors": errors,
                           "coverage": accepted / len(ordered),
                           "generalized_risk": errors / len(ordered),
                           "selective_risk": errors / accepted})
    return points


def generalized_risk_area(points):
    """Integrate whole-tie curve points by trapezoids from (0, 0) to full coverage."""
    if not points:
        raise ValueError("generalized risk area requires risk-coverage points")
    total = points[-1]["accepted"]
    previous_accepted = previous_errors = twice_scaled_area = 0
    for point in points:
        accepted, errors = point["accepted"], point["accepted_errors"]
        twice_scaled_area += (accepted - previous_accepted) * (errors + previous_errors)
        previous_accepted, previous_errors = accepted, errors
    return twice_scaled_area / (2 * total ** 2)
