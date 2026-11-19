import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ushield.evaluation.review import review_report


class ReviewTests(unittest.TestCase):
    def test_review_routes_leave_issued_verdicts_intact(self):
        report = review_report([1, 0, 1, 0, 1],
                               ["ATTACK", "ATTACK", "BENIGN", "BENIGN", "ATTACK"],
                               [True, True, True, True, False])
        counts = report["issued_verdict_metrics"]["counts"]
        self.assertEqual((counts["detected_attacks"], counts["false_alerts"],
                          counts["missed_attacks"], counts["abstained"]), (2, 1, 1, 0))
        both = report["routes"]["all_flagged"]
        benign = report["routes"]["predicted_benign_only"]
        self.assertEqual((both["rows_in_review"]["count"], benign["rows_in_review"]["count"]), (4, 2))
        self.assertEqual(both["review_error_yield"]["rate"], 0.5)
        self.assertEqual(benign["correct_alerts_in_review"]["count"], 0)
        self.assertEqual(benign["missed_attacks_in_review"]["rate"], 1.0)
        self.assertEqual(benign["errors_outside_review"], 1)

    def test_empty_queue_and_invalid_flags(self):
        result = review_report([0], ["BENIGN"], [False])["routes"]["all_flagged"]
        self.assertIsNone(result["review_error_yield"]["rate"])
        self.assertEqual(result["review_error_yield"]["undefined_reason"], "no reviewed rows")
        for decisions, flags in ((["ABSTAIN"], [True]), (["BENIGN"], [1]), (["BENIGN"], [])):
            with self.subTest(decisions=decisions, flags=flags), self.assertRaises(ValueError):
                review_report([0], decisions, flags)

    @unittest.skipUnless(importlib.util.find_spec("sklearn"), "install the smoke extra")
    def test_offline_report_validates_all_frozen_decisions(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            run, output = Path(directory) / "run", Path(directory) / "review.json"
            subprocess.run([sys.executable, str(root / "examples" / "synthetic_pipeline.py"),
                            "--output", str(run)], check=True, capture_output=True, text=True)
            command = [sys.executable, str(root / "examples" / "compare_review_flags.py"),
                       str(run), "--output", str(output)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            report, = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(len(report["comparisons"]), 8)
            for comparison in report["comparisons"]:
                routed = comparison["advisory"]
                self.assertEqual(routed["issued_verdict_metrics"]["counts"]["abstained"], 0)
                self.assertEqual(routed["routes"]["all_flagged"]["rows_in_review"]["count"],
                                 comparison["issued_with_hard_rejection"]["counts"]["abstained"])

            flags_path = Path(directory) / "flags.csv"
            subprocess.run([*command[:-1], str(flags_path), "--per-record"],
                           check=True, capture_output=True, text=True)
            with flags_path.open(newline="", encoding="utf-8") as stream:
                flags = list(csv.DictReader(stream))
            self.assertTrue(any(row["review_flag"] == "1" and row["issued_verdict"] == "ATTACK"
                                for row in flags))
            self.assertTrue(all(row["issued_verdict"] in ("ATTACK", "BENIGN") for row in flags))
            self.assertEqual({row["data_mode"] for row in flags}, {"synthetic_smoke_test"})
            self.assertNotIn("truth", flags[0])

            path = run / "predictions.csv"
            with path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            row = next(row for row in rows if row["policy"] == "sl_support"
                       and row["decision"] == "ABSTAIN")
            row["rejection_score"] = "-1e99"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            output.unlink()
            invalid = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertIn("decisions differ from frozen rejection", invalid.stderr)
            self.assertFalse(output.exists())
