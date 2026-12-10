import importlib.util
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from ushield.data import build_split, fixture, model_inputs
from ushield.evaluation import (apply_rejection, binary_decisions, evaluate_predictions,
                                evaluation_ids, fit_rejection_threshold,
                                margin_rejection_scores, risk_coverage_curve,
                                select_attack_threshold, selective_metrics,
                                sl_uncertainty_log_odds, truth_by_id)
from ushield.evaluation.evaluate import check_metrics_file, metrics_document
from ushield.evaluation.metrics import generalized_risk_area, rejection_costs
from ushield.opinion import opinion_from_probability


class MetricTests(unittest.TestCase):
    def test_hand_computed_table(self):
        # benign: correct, false alert, abstain; attack: detected, missed, abstain
        m = selective_metrics([0, 0, 0, 1, 1, 1],
                              ["BENIGN", "ATTACK", "ABSTAIN", "ATTACK", "BENIGN", "ABSTAIN"])
        self.assertEqual(m["counts"], {
            "total": 6, "benign": 3, "attacks": 3, "accepted": 4, "abstained": 2,
            "accepted_errors": 2, "false_alerts": 1, "missed_attacks": 1,
            "detected_attacks": 1, "benign_abstentions": 1, "attack_abstentions": 1})
        self.assertEqual(m["rates"]["coverage"], 4 / 6)
        self.assertEqual(m["rates"]["selective_risk"], 0.5)
        # FPR and recall keep abstained rows in their denominators.
        self.assertEqual(m["rates"]["benign_fpr"], 1 / 3)
        self.assertEqual(m["rates"]["attack_recall"], 1 / 3)
        self.assertEqual(m["rates"]["benign_abstention_rate"], 1 / 3)
        self.assertEqual(m["rates"]["attack_abstention_rate"], 1 / 3)
        self.assertEqual(m["undefined"], {})

    def test_zero_coverage_has_explicit_undefined_risk(self):
        m = selective_metrics([0, 1], ["ABSTAIN", "ABSTAIN"])
        self.assertEqual(m["rates"]["coverage"], 0.0)
        self.assertIsNone(m["rates"]["selective_risk"])
        self.assertIn("zero coverage", m["undefined"]["selective_risk"])
        self.assertEqual(m["rates"]["benign_fpr"], 0.0)
        self.assertEqual(m["rates"]["attack_recall"], 0.0)
        json.dumps(m, allow_nan=False)

    def test_missing_classes(self):
        no_attacks = selective_metrics([0, 0], ["BENIGN", "ATTACK"])
        for rate in ("attack_recall", "attack_abstention_rate"):
            self.assertIsNone(no_attacks["rates"][rate])
            self.assertEqual(no_attacks["undefined"][rate], "no attack records")
        self.assertEqual(no_attacks["rates"]["benign_fpr"], 0.5)
        no_benign = selective_metrics([1], ["ATTACK"])
        self.assertIsNone(no_benign["rates"]["benign_fpr"])
        self.assertEqual(no_benign["undefined"]["benign_fpr"], "no benign records")

    def test_invalid_inputs(self):
        for truths, decisions in (([], []), ([0], []), ([True], ["BENIGN"]),
                                  ([2], ["BENIGN"]), (["1"], ["ATTACK"]),
                                  ([0], ["attack"])):
            with self.assertRaises(ValueError):
                selective_metrics(truths, decisions)

    def test_risk_coverage_curve_keeps_ties_together(self):
        truths = [0, 1, 0, 1]
        decisions = ["BENIGN", "BENIGN", "ATTACK", "ATTACK"]  # errors at rows 1 and 2
        points = risk_coverage_curve(truths, decisions, [0.1, 0.5, 0.5, 0.9])
        self.assertEqual([(p["accepted"], p["selective_risk"]) for p in points],
                         [(1, 0.0), (3, 2 / 3), (4, 0.5)])
        with self.assertRaises(ValueError):
            risk_coverage_curve(truths, ["ABSTAIN"] * 4, [0, 0, 0, 0])
        with self.assertRaises(ValueError):
            risk_coverage_curve(truths, decisions, [0, 0, math.nan, 0])

    def test_generalized_risk_area_uses_whole_ties_and_the_zero_origin(self):
        truths = [0, 1, 0, 1]
        decisions = ["BENIGN", "BENIGN", "ATTACK", "ATTACK"]
        points = risk_coverage_curve(truths, decisions, [0.1, 0.5, 0.5, 0.9])
        self.assertEqual([(point["accepted"], point["generalized_risk"]) for point in points],
                         [(1, 0.0), (3, 0.5), (4, 0.5)])
        self.assertEqual(generalized_risk_area(points), 0.25)
        tied = risk_coverage_curve(truths, decisions, [0.5] * 4)
        self.assertEqual([point["accepted"] for point in tied], [4])
        self.assertEqual(generalized_risk_area(tied), 0.25)
        reordered = (1, 2, 0, 3)
        reordered_ties = risk_coverage_curve([truths[i] for i in reordered],
                                             [decisions[i] for i in reordered], [0.5] * 4)
        self.assertEqual(tied, reordered_ties)
        with self.assertRaises(ValueError):
            generalized_risk_area([])

    def test_rejection_costs_capture_withheld_alerts_at_fixed_error_count(self):
        labels = [0, 0, 1, 1]
        baseline = selective_metrics(labels, ["BENIGN", "ATTACK", "ATTACK", "BENIGN"])
        withheld = selective_metrics(labels, ["ABSTAIN", "ATTACK", "ABSTAIN", "BENIGN"])
        costs = rejection_costs(withheld, baseline)
        expected = {"generalized_risk": (2, 4, 0.5),
                    "withheld_correct_alerts": (1, 1, 1.0),
                    "accepted_misses": (1, 2, 0.5),
                    "benign_false_alerts": (1, 2, 0.5),
                    "benign_abstentions": (1, 2, 0.5)}
        for name, values in expected.items():
            self.assertEqual((costs[name]["count"], costs[name]["denominator"], costs[name]["rate"]),
                             values)

        all_withheld = rejection_costs(selective_metrics(labels, ["ABSTAIN"] * 4), baseline)
        self.assertEqual(all_withheld["generalized_risk"]["rate"], 0.0)
        self.assertEqual(all_withheld["withheld_correct_alerts"]["rate"], 1.0)

        no_alerts = selective_metrics([0, 1], ["BENIGN", "BENIGN"])
        undefined = rejection_costs(no_alerts, no_alerts)["withheld_correct_alerts"]
        self.assertIsNone(undefined["rate"])
        self.assertEqual(undefined["undefined_reason"], "baseline issued no correct alerts")


class PolicyTests(unittest.TestCase):
    def test_validation_support_budget_keeps_ties_and_checks_denominators(self):
        from ushield.evaluation.policies import fit_support_budget

        result = fit_support_budget([0, 2, 2, 3, 5, 9], [1, 1, 0, 0, 1, 1],
                                    ["ATTACK", "ATTACK", "BENIGN", "ATTACK", "ATTACK", "BENIGN"],
                                    alert_pct=34, benign_pct=50)
        self.assertEqual(result["threshold"], 2)
        self.assertEqual(result["boundary_tie"], 2)
        self.assertEqual(result["validation_budget"]["correct_alerts"]["withheld"], 1)
        self.assertEqual(result["validation_budget"]["benign"]["withheld"], 1)
        with self.assertRaisesRegex(ValueError, "correct_alerts"):
            fit_support_budget([0, 1], [0, 1], ["ATTACK", "BENIGN"], alert_pct=2, benign_pct=10)

    def test_threshold_accepts_whole_boundary_tie(self):
        fitted = fit_rejection_threshold([0.9, 0.2, 0.2, 0.1, 0.2], 0.5)
        self.assertEqual(fitted["threshold"], 0.2)
        self.assertEqual(fitted["accepted"], 4)
        self.assertEqual(fitted["actual_coverage"], 0.8)
        self.assertEqual(fitted["boundary_tie"], 3)
        self.assertEqual(fit_rejection_threshold([3, 1, 2], 1.0)["threshold"], 3)

    def test_exact_target_is_not_inflated_by_float_error(self):
        fitted = fit_rejection_threshold(list(range(10)), 0.9)
        self.assertEqual((fitted["threshold"], fitted["accepted"]), (8, 9))

    def test_constant_scores_are_one_tie(self):
        fitted = fit_rejection_threshold([0.25] * 7, 0.5)
        self.assertEqual((fitted["actual_coverage"], fitted["boundary_tie"]), (1.0, 7))

    def test_invalid_threshold_inputs(self):
        for scores, target in (([], 0.9), ([0.1, math.inf], 0.9), ([0.1], 0),
                               ([0.1], 1.5), ([0.1], math.nan)):
            with self.assertRaises(ValueError):
                fit_rejection_threshold(scores, target)

    def test_apply_rejection_keeps_binary_decision(self):
        self.assertEqual(apply_rejection(["ATTACK", "BENIGN", "ATTACK"], [0.1, 0.2, 0.3], 0.2),
                         ["ATTACK", "BENIGN", "ABSTAIN"])
        with self.assertRaises(ValueError):
            apply_rejection(["ABSTAIN"], [0.0], 1.0)
        with self.assertRaises(ValueError):
            apply_rejection(["ATTACK", "BENIGN"], [0.1], 1.0)
        self.assertEqual(apply_rejection([], [], 1.0), [])
        with self.assertRaisesRegex(ValueError, "one rejection score"):
            apply_rejection([], iter([0.1]), 1.0)

    def test_binary_decision_and_margin_tie_at_threshold(self):
        self.assertEqual(binary_decisions([0.49, 0.5, 0.51], 0.5), ["BENIGN", "ATTACK", "ATTACK"])
        scores = margin_rejection_scores([0.5, 0.9, 0.1, 0.6], 0.5)
        self.assertEqual(scores[0], 0.0)  # on the threshold: withheld first
        self.assertEqual(scores[1], scores[2])  # symmetric margins tie
        self.assertEqual(max(range(4), key=scores.__getitem__), 0)
        with self.assertRaises(ValueError):
            binary_decisions([1.2], 0.5)

    def test_attack_threshold_on_validation(self):
        # 0.5 separates perfectly and is preferred among equal candidates.
        chosen = select_attack_threshold([0.1, 0.2, 0.8, 0.9], [0, 0, 1, 1])
        self.assertEqual(chosen["attack_threshold"], 0.5)
        self.assertEqual(chosen["validation_balanced_accuracy"], 1.0)
        # Shifted scores: only a midpoint between 0.7 and 0.8 separates.
        shifted = select_attack_threshold([0.6, 0.7, 0.8, 0.9], [0, 0, 1, 1])
        self.assertAlmostEqual(shifted["attack_threshold"], 0.75)
        with self.assertRaises(ValueError):
            select_attack_threshold([0.1, 0.2], [0, 0])
        with self.assertRaises(ValueError):
            select_attack_threshold([0.1, 0.9], [0, True])

    def test_threshold_matches_exhaustive_counts_with_ties(self):
        rng = random.Random(42)
        values = [0.0, 0.1, math.nextafter(0.1, 1.0), 0.25, 0.5, 0.9, 1.0]
        for _ in range(40):
            probabilities = rng.choices(values, k=48)
            truths = [0, 1] + rng.choices([0, 1], weights=[4, 1], k=46)
            default = rng.choice(values)
            distinct = sorted(set(probabilities))
            candidates = {default, *((lower + upper) / 2
                                     for lower, upper in zip(distinct, distinct[1:]))}
            benign, attacks = truths.count(0), truths.count(1)

            def exhaustive_score(threshold):
                true_positives = sum(t == 1 and p >= threshold
                                     for p, t in zip(probabilities, truths))
                true_negatives = sum(t == 0 and p < threshold
                                     for p, t in zip(probabilities, truths))
                return true_positives * benign + true_negatives * attacks

            best = max(candidates, key=lambda t: (exhaustive_score(t), -abs(t - default), -t))
            result = select_attack_threshold(probabilities, truths, default=default)
            self.assertEqual(result["attack_threshold"], best)
            self.assertEqual(result["validation_balanced_accuracy"],
                             exhaustive_score(best) / (2 * benign * attacks))
            self.assertEqual(result["candidates"], len(candidates))

    def test_sl_log_odds_matches_opinions_and_never_saturates(self):
        probabilities = [0.013, 0.37, 0.5, 0.91, 0.999]
        fixed = sl_uncertainty_log_odds([math.log(10.0)] * len(probabilities))
        self.assertEqual(len(set(fixed)), 1)  # one true tie for fixed evidence
        for p in probabilities:
            u = opinion_from_probability(p, 10.0).uncertainty
            self.assertAlmostEqual(math.log(u / (1 - u)), fixed[0], places=10)
        # Support evidence N = 10 * exp(-d): u rounds to 1.0 for the far rows,
        # but their log-odds stay distinct and ordered by distance.
        distances = [0.5, 2.0, 40.0, 60.0, 900.0]
        saturated = [opinion_from_probability(0.5, 10 * math.exp(-d)).uncertainty
                     for d in distances]
        self.assertEqual(saturated[-3:], [1.0, 1.0, 1.0])
        ranked = sl_uncertainty_log_odds([math.log(10.0) - d for d in distances])
        self.assertEqual(ranked, sorted(ranked))
        self.assertEqual(len(set(ranked)), len(distances))
        with self.assertRaises(ValueError):
            sl_uncertainty_log_odds([math.inf])
        with self.assertRaises(ValueError):
            sl_uncertainty_log_odds([0.0], prior_weight=0)


    def test_support_rejection_is_invariant_to_distance_scale(self):
        # With a fixed evidence cap, log-odds of u is affine in distance for any
        # positive scale: the frozen rejection set equals distance rejection.
        validation = [0.1, 0.4, 0.4, 0.9, 1.5, 3.0, 7.0, 20.0, 80.0, 600.0]
        test = [0.05, 0.4, 0.95, 2.0, 50.0, 700.0, 3.0, 0.4]
        base = ["ATTACK", "BENIGN"] * 4

        def decisions(scores_for):
            fitted = fit_rejection_threshold(scores_for(validation), 0.9)
            return apply_rejection(base, scores_for(test), fitted["threshold"])

        by_distance = decisions(lambda ds: ds)
        for scale in (0.02, 0.4, 1.0, 37.0, 1e4):
            by_sl = decisions(lambda ds, s=scale: sl_uncertainty_log_odds(
                [math.log(10.0) - d / s for d in ds]))
            self.assertEqual(by_sl, by_distance, scale)

class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.truths = {"b1": 0, "b2": 0, "a1": 1, "ood": 1}
        self.allowed = {"id": {"b1", "b2", "a1"}, "ood": {"b1", "b2", "ood"}}
        self.partitions = {"b1": "id_test", "b2": "id_test", "a1": "id_test", "ood": "ood_attack"}

    def rows(self):
        rows = []
        for policy, decisions in (("no_rejection", ["BENIGN", "ATTACK", "ATTACK"]),
                                  ("margin", ["BENIGN", "ABSTAIN", "ATTACK"])):
            for rid, probability, decision in zip(("b1", "b2", "a1"), (0.1, 0.5, 0.9), decisions):
                rows.append({"model": "m", "policy": policy, "evaluation": "id",
                             "record_id": rid, "split": "id_test",
                             "truth": str(self.truths[rid]),
                             "probability": str(probability), "decision": decision})
        return rows

    def test_recomputes_by_model_policy_and_evaluation(self):
        results = evaluate_predictions(self.rows(), self.truths, allowed_ids=self.allowed)
        self.assertEqual(results["m"]["no_rejection"]["id"]["counts"]["false_alerts"], 1)
        margin = results["m"]["margin"]["id"]
        self.assertEqual(margin["rates"]["coverage"], 2 / 3)
        self.assertEqual(margin["rates"]["selective_risk"], 0.0)
        self.assertEqual(margin["rates"]["benign_fpr"], 0.0)

    def test_rejects_invalid_or_inconsistent_rows(self):
        corruptions = [
            lambda rows: rows.append(dict(rows[0])),                      # duplicate key
            lambda rows: rows[0].update(record_id="unknown"),             # unknown ID
            lambda rows: rows[0].update(record_id="ood"),                 # outside evaluation
            lambda rows: rows[0].update(truth="1"),                       # truth disagreement
            lambda rows: rows[0].update(probability="nan"),               # non-finite score
            lambda rows: rows[0].update(probability="1.5"),               # out of range
            lambda rows: rows[0].update(decision="MAYBE"),                # bad decision
            lambda rows: rows[0].update(policy=""),                       # missing field
            lambda rows: rows[4].update(probability="0.6"),               # policy score differs
            lambda rows: rows.pop(),                                      # policy ID sets differ
            lambda rows: rows[0].update(split="ood_attack"),              # wrong partition
        ]
        for corrupt in corruptions:
            rows = self.rows()
            corrupt(rows)
            with self.assertRaises(ValueError):
                evaluate_predictions(rows, self.truths, allowed_ids=self.allowed,
                                     partitions=self.partitions)

    def test_metrics_file_check(self):
        results = evaluate_predictions(self.rows(), self.truths)
        manifest = {"data_mode": "synthetic_smoke_test"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "metrics.json").write_text(json.dumps(metrics_document(manifest, results)))
            check_metrics_file(path, results)
            tampered = json.loads(json.dumps(metrics_document(manifest, results)))
            tampered["results"]["m"]["margin"]["id"]["rates"]["coverage"] = 1.0
            (path / "metrics.json").write_text(json.dumps(tampered))
            with self.assertRaisesRegex(ValueError, "differs"):
                check_metrics_file(path, results)

    def test_evaluation_ids_reuse_only_id_test_benign(self):
        split = {"membership": {"id_test": ["b", "a"], "ood_attack": ["o"]},
                 "record_metadata": {"b": {"label": 0}, "a": {"label": 1}, "o": {"label": 1}}}
        self.assertEqual(evaluation_ids(split), {"id": {"a", "b"}, "ood": {"b", "o"}})
        split["record_metadata"]["a"]["label"] = True
        with self.assertRaises(ValueError):
            truth_by_id(split)


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "install the smoke extra")
class BaselineTests(unittest.TestCase):
    def test_calibrated_baselines_on_fixture(self):
        from ushield.evaluation.baselines import MODELS, attack_probabilities, fit_calibrated

        records, schema = fixture(42)
        splits, _ = build_split(records, feature_schema=schema, held_out_subtype="ddos_beta",
                                seed=42)
        (train_x, train_y), (cal_x, cal_y), (val_x, _) = (
            model_inputs(splits[p]) for p in ("train", "calibration", "validation"))
        for name in MODELS:
            first = fit_calibrated(name, train_x, train_y, cal_x, cal_y, seed=42)
            second = fit_calibrated(name, train_x, train_y, cal_x, cal_y, seed=42)
            p = attack_probabilities(first, val_x)
            self.assertEqual(p, attack_probabilities(second, val_x))
            self.assertTrue(all(math.isfinite(v) and 0 <= v <= 1 for v in p))
            # The base estimator was fitted on train and never refitted on calibration.
            base = first.calibrated_classifiers_[0].estimator.estimator
            self.assertEqual(base.n_features_in_, len(schema))
        with self.assertRaisesRegex(ValueError, "both classes"):
            fit_calibrated(MODELS[0], train_x, [0] * len(train_y), cal_x, cal_y, seed=42)


if __name__ == "__main__":
    unittest.main()
