"""Measure an advisory review queue while keeping every binary verdict issued."""

from .metrics import selective_metrics


def review_report(truths, decisions, flags):
    """Count what enters review, using labels only for retrospective measurement."""
    truths, decisions, flags = list(truths), list(decisions), list(flags)
    if len(flags) != len(decisions) or any(type(flag) is not bool for flag in flags):
        raise ValueError("review requires one boolean flag per verdict")
    if any(verdict not in ("BENIGN", "ATTACK") for verdict in decisions):
        raise ValueError("review requires binary verdicts")
    baseline = selective_metrics(truths, decisions)
    counts = baseline["counts"]

    def rate(numerator, denominator, population):
        return {"count": numerator, "denominator": denominator,
                "rate": numerator / denominator if denominator else None,
                "undefined_reason": None if denominator else f"no {population}"}

    def queue(mask):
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

    return {
        "issued_verdict_metrics": baseline,
        "routes": {
            "all_flagged": queue(flags),
            "predicted_benign_only": queue(
                flag and verdict == "BENIGN" for flag, verdict in zip(flags, decisions)
            ),
        },
    }
