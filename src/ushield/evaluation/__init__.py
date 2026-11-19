"""Policy evaluation shared by the synthetic run and the public pilot.

``metrics``, ``policies`` and ``evaluate`` use the standard library only.
``ushield.evaluation.baselines`` needs the ``smoke`` extra (scikit-learn) and is
not imported here.
"""

from .evaluate import (curves_from_predictions, evaluate_predictions, evaluation_ids,
                       metrics_document, partition_by_id, truth_by_id)
from .metrics import DECISIONS, risk_coverage_curve, selective_metrics
from .policies import (ATTACK_THRESHOLD_RULE, POLICIES, TIE_RULE, apply_rejection,
                       binary_decisions, fit_rejection_threshold, margin_rejection_scores,
                       select_attack_threshold, sl_uncertainty_log_odds)

__all__ = ["ATTACK_THRESHOLD_RULE", "DECISIONS", "POLICIES", "TIE_RULE", "apply_rejection",
           "binary_decisions", "curves_from_predictions", "evaluate_predictions",
           "evaluation_ids", "fit_rejection_threshold", "margin_rejection_scores",
           "metrics_document", "partition_by_id", "risk_coverage_curve", "select_attack_threshold",
           "selective_metrics", "sl_uncertainty_log_odds", "truth_by_id"]
