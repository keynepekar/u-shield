import csv
import importlib.util
import json
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "install the smoke extra")
class SyntheticPipelineTests(unittest.TestCase):
    def test_reproducible_and_held_out(self):
        script = Path(__file__).resolve().parents[1] / "examples" / "synthetic_pipeline.py"
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "first", Path(directory) / "second"
            for output in (first, second):
                subprocess.run([sys.executable, str(script), "--output", str(output)],
                               check=True, capture_output=True, text=True)
            replay = subprocess.run(
                [sys.executable, "-m", "ushield.replay", str(first),
                 "--evaluation", "ood", "--decision", "ABSTAIN", "--limit", "1"],
                check=True, capture_output=True, text=True,
            )
            self.assertIn("OFFLINE DATASET REPLAY", replay.stdout)
            self.assertIn("mode=synthetic_smoke_test", replay.stdout)
            self.assertEqual(replay.stdout.count("decision=ABSTAIN"), 1)
            self.assertEqual((first / "predictions.csv").read_bytes(),
                             (second / "predictions.csv").read_bytes())
            self.assertEqual((first / "split_manifest.json").read_bytes(),
                             (second / "split_manifest.json").read_bytes())
            manifest = json.loads((first / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["data_mode"], "synthetic_smoke_test")
            self.assertTrue(manifest["equivalence_check"]["sl_support_matches_support_distance"])
            self.assertEqual(hashlib.sha256((first / "split_manifest.json").read_bytes()).hexdigest(),
                             manifest["split_manifest_sha256"])
            split_manifest = json.loads((first / "split_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(split_manifest["exclusion_counts"],
                             {"invalid_features": 1, "held_out_feature_collision": 1})
            self.assertEqual(manifest["split_ids"], split_manifest["membership"])
            self.assertGreaterEqual(manifest["validation_actual_coverage"], 0.90)
            self.assertIn("split_integrity=verified", replay.stdout)
            splits = manifest["split_ids"]
            sets = [set(ids) for ids in splits.values()]
            self.assertEqual(sum(map(len, sets)), len(set.union(*sets)))
            with (first / "predictions.csv").open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertTrue(rows)
            held_out = [row for row in rows if row["subtype"] == split_manifest["held_out_subtype"]]
            self.assertTrue(held_out)
            self.assertTrue(all(row["evaluation"] == "ood" for row in held_out))
            self.assertTrue(all(row["record_id"] not in {"invalid-row", "known-ood-twin"}
                                for row in rows))
            partition_of = {rid: p for p, ids in split_manifest["membership"].items() for rid in ids}
            self.assertTrue(all(row["split"] == partition_of[row["record_id"]] for row in rows))
            self.assertEqual({row["split"] for row in rows}, {"id_test", "ood_attack"})
            opinion_rows = [row for row in rows if row["uncertainty"]]
            self.assertTrue(opinion_rows)
            self.assertTrue(all(abs(float(row["belief"]) + float(row["disbelief"])
                                    + float(row["uncertainty"]) - 1) < 1e-12
                                for row in opinion_rows))
            policies = manifest["policies"]
            self.assertEqual(len(rows), len({(r["model"], r["policy"], r["evaluation"],
                                              r["record_id"]) for r in rows}))
            for model in ("logistic_regression", "random_forest"):
                benign_id = {r["record_id"] for r in rows if r["model"] == model
                             and r["evaluation"] == "id" and r["truth"] == "0"}
                benign_ood = {r["record_id"] for r in rows if r["model"] == model
                              and r["evaluation"] == "ood" and r["truth"] == "0"}
                self.assertEqual(benign_id, benign_ood)
                for evaluation in ("id", "ood"):
                    by_policy = {policy: {r["record_id"]: r for r in rows if r["model"] == model
                                          and r["evaluation"] == evaluation
                                          and r["policy"] == policy} for policy in policies}
                    reference = by_policy["no_rejection"]
                    for policy, records in by_policy.items():
                        # Same records, calibrated scores and binary decision for every policy.
                        self.assertEqual(set(records), set(reference))
                        for rid, row in records.items():
                            self.assertEqual(row["probability"], reference[rid]["probability"])
                            self.assertEqual(row["base_decision"], reference[rid]["decision"])
                            self.assertIn(row["decision"], ("ABSTAIN", row["base_decision"]))
                    # Fixed evidence has one constant uncertainty: a single accepted tie.
                    self.assertTrue(all(r["decision"] != "ABSTAIN"
                                        for r in by_policy["sl_fixed_evidence"].values()))
                    # Support uncertainty is monotone in distance: identical accepted sets.
                    self.assertEqual(
                        {rid for rid, r in by_policy["sl_support"].items() if r["decision"] == "ABSTAIN"},
                        {rid for rid, r in by_policy["support_distance"].items() if r["decision"] == "ABSTAIN"})
                frozen = manifest["frozen_policies"][model]
                self.assertEqual(frozen["policies"]["sl_fixed_evidence"]["boundary_tie"],
                                 len(split_manifest["membership"]["validation"]))
                for policy in policies[1:]:
                    self.assertGreaterEqual(frozen["policies"][policy]["actual_coverage"], 0.90)

            evaluation = subprocess.run(
                [sys.executable, "-m", "ushield.evaluation", str(first),
                 "--curves", str(Path(directory) / "curves.csv")],
                check=True, capture_output=True, text=True)
            self.assertIn("SYNTHETIC SMOKE TEST", evaluation.stdout)
            self.assertIn("metrics.json: matches recomputation", evaluation.stdout)
            metrics = json.loads((first / "metrics.json").read_text(encoding="utf-8"))
            self.assertEqual(set(metrics["results"]["random_forest"]), set(policies))
            self.assertTrue((Path(directory) / "curves.csv").read_text(encoding="utf-8"))
            self.assertEqual((first / "metrics.json").read_bytes(),
                             (second / "metrics.json").read_bytes())

            diagnostics = Path(directory) / "score-diagnostics.json"
            command = [sys.executable, str(script.with_name("score_diagnostics.py")),
                       str(first), "--output", str(diagnostics)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            report, = json.loads(diagnostics.read_text(encoding="utf-8"))
            self.assertEqual(report["data_mode"], "synthetic_smoke_test")
            scores = report["scores_before_abstention"]
            self.assertEqual(len(scores), 12)
            self.assertTrue(all(item["records"] == (29 if item["evaluation"] == "ood" else 9)
                                for item in scores))
            rf_ood = next(item for item in scores if item["model"] == "random_forest"
                          and item["evaluation"] == "ood" and item["score"] == "sl_support")
            rows_rf_ood = [row for row in rows if row["model"] == "random_forest"
                           and row["evaluation"] == "ood" and row["policy"] == "sl_support"]
            expected_brier = sum((float(row["projected_probability"]) - int(row["truth"])) ** 2
                                 for row in rows_rf_ood) / len(rows_rf_ood)
            self.assertAlmostEqual(rf_ood["brier"], expected_brier)

            prediction_path = first / "predictions.csv"
            corrupt = next(row for row in rows if row["policy"] == "sl_support")
            corrupt["projected_probability"] = 2.0
            with prediction_path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            diagnostics.unlink()
            invalid = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertIn("projected probability does not match", invalid.stderr)
            self.assertFalse(diagnostics.exists())


if __name__ == "__main__":
    unittest.main()
