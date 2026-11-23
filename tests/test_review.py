import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ushield.evaluation.review import review_abstentions_at_capacity, review_at_capacity, review_report


class ReviewTests(unittest.TestCase):
    def test_expanded_icmp_syn_batch_requires_six_distinct_cells_and_one_source_selection(self):
        from examples.compare_abstention_review import verify_expanded_icmp_syn
        from ushield.data.audit import ARCHIVE_SHA256

        manifest = {"data_mode": "measured_public_dataset", "dataset": "CICIoT2023",
                    "archive_sha256": ARCHIVE_SHA256}
        runs = [Path(f"{target}-{seed}") for target in ("ICMP", "SYN") for seed in (42, 43, 44)]
        counts = {"benign": 4, "ICMP": 27, "SYN": 16, "UDP": 21}
        sources = [{"subtype": subtype, "path": f"{subtype}-{i}.csv", "sha256": f"{i:064x}"}
                   for subtype, n in counts.items() for i in range(n)]
        splits = {path: {"group_strategy": "exploratory_file_disjoint",
                         "held_out_subtype": path.name.split("-")[0],
                         "seed": int(path.name.split("-")[1]), "sources": sources,
                         "sampling": {"per_file": 1000, "seed": int(path.name.split("-")[1])}}
                  for path in runs}
        with patch("examples.compare_abstention_review._manifest", return_value=manifest), patch(
                "examples.compare_abstention_review._split_manifest", side_effect=lambda p, _: splits[p]):
            verify_expanded_icmp_syn(runs)
            with self.assertRaisesRegex(ValueError, "duplicate held-out subtype/seed"):
                verify_expanded_icmp_syn([runs[0], *runs[:-1]])
            final = splits[runs[-1]]
            final["sampling"]["per_file"] = 2000
            with self.assertRaisesRegex(ValueError, "expected 1000 sampled rows"):
                verify_expanded_icmp_syn(runs)
            final["sampling"]["per_file"] = 1000
            final["sources"] = [{**sources[0], "sha256": "f" * 64}, *sources[1:]]
            with self.assertRaisesRegex(ValueError, "source paths or digests differ"):
                verify_expanded_icmp_syn(runs)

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

    def test_equal_capacity_is_capped_by_eligible_benign_verdicts(self):
        report = review_at_capacity(
            [1, 0, 1, 0, 1], ["BENIGN"] * 4 + ["ATTACK"], ["a", "b", "c", "d", "e"],
            {"margin": [4, 3, 2, 1, 100], "sl_support": [1, 4, 2, 3, 100]}, (1, 40, 100),
        )
        empty, equal, full = report
        self.assertEqual(empty["slots"], 0)
        self.assertIsNone(empty["policies"]["margin"]["boundary_tie"])
        self.assertEqual(equal["slots"], 2)
        for policy, missed in (("margin", 1), ("sl_support", 0)):
            q = equal["policies"][policy]["queue"]
            self.assertEqual(q["rows_in_review"]["count"], 2)
            self.assertEqual(q["missed_attacks_in_review"]["count"], missed)
            self.assertEqual(full["policies"][policy]["queue"]["rows_in_review"]["count"], 4)

    def test_tie_ranking_is_stable_and_bounds_show_label_sensitivity(self):
        def measure(truth, ids):
            return review_at_capacity(truth, ["BENIGN"] * 4, ids, {"margin": [1] * 4}, (50,))

        first = measure([1, 0, 1, 0], ["a", "b", "c", "d"])
        self.assertEqual(first, measure([0, 1, 0, 1], ["d", "c", "b", "a"]))
        boundary = first[0]["policies"]["margin"]["boundary_tie"]
        self.assertEqual(boundary, {"size": 4, "reviewed": 2, "min_missed_attacks_in_review": 0,
                                    "max_missed_attacks_in_review": 2})
        with self.assertRaisesRegex(ValueError, "finite"):
            review_at_capacity([0], ["BENIGN"], ["a"], {"margin": [float("nan")]}, (50,))

    def test_abstention_review_matches_used_slots_and_counts_withheld_alerts(self):
        truths = [1, 0, 1, 0, 1]
        binary = ["ATTACK", "ATTACK", "BENIGN", "BENIGN", "ATTACK"]
        ids = ["a", "b", "c", "d", "e"]
        scores = [0.9, 0.9, 0.65, 0.2, 0.95]
        policies = {"margin": ["ABSTAIN", "ABSTAIN", "ABSTAIN", "BENIGN", "ATTACK"],
                    "sl_support": ["ABSTAIN", "ATTACK", "BENIGN", "ABSTAIN", "ATTACK"]}
        result = review_abstentions_at_capacity(truths, binary, ids, scores, policies, (1, 10))
        self.assertEqual(result["test_counts"]["detected_attacks"], 2)
        first, capped = result["points"]
        margin = first["policies"]["margin"]
        support = first["policies"]["sl_support"]
        self.assertEqual(margin["uniform_expected_correct_alerts"], 1 / 3)
        self.assertEqual(margin["boundary_tie"], {"size": 2, "reviewed": 1,
                                                  "min_correct_alerts": 0, "max_correct_alerts": 1})
        self.assertEqual(support["correct_alerts_in_review"], 1)
        self.assertEqual(capped["matched_slots_used"], 2)
        for queue in capped["policies"].values():
            self.assertEqual(queue["issued_correct_alerts"], 1)
            self.assertEqual(queue["withheld_correct_alerts"], 1)
            self.assertEqual(queue["correct_alerts_in_review"], 1)
            self.assertEqual(queue["benign_in_review"], 1)
        self.assertEqual(capped["policies_at_requested_cap"]["margin"]["slots_used"], 3)
        self.assertEqual(capped["policies_at_requested_cap"]["margin"]["other_attacks_in_review"], 1)

        empty = review_abstentions_at_capacity(
            truths, binary, ids, scores, {**policies, "margin": binary}, (5,))["points"][0]
        self.assertEqual(empty["matched_slots_used"], 0)
        self.assertIsNone(empty["policies"]["margin"]["uniform_expected_correct_alerts"])
        self.assertEqual(empty["policies"]["sl_support"]["uniform_expected_correct_alerts"], 0)
        self.assertEqual(empty["policies_at_requested_cap"]["margin"]["slots_used"], 0)
        self.assertEqual(empty["policies_at_requested_cap"]["sl_support"]["correct_alerts_in_review"], 1)

    @unittest.skipUnless(importlib.util.find_spec("sklearn"), "install the smoke extra")
    def test_offline_report_validates_all_frozen_decisions(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            run, output = Path(directory) / "run", Path(directory) / "review.json"
            subprocess.run([sys.executable, str(root / "examples" / "synthetic_pipeline.py"),
                            "--output", str(run)], check=True, capture_output=True, text=True)
            command = [sys.executable, str(root / "examples" / "compare_review_flags.py"),
                       str(run), "--output", str(output)]
            subprocess.run([*command, "--capacity-pct", "10"], check=True, capture_output=True,
                           text=True)
            report, = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(len(report["comparisons"]), 8)
            equal_queues = report["capacity_comparison"]["comparisons"]
            self.assertEqual(len(equal_queues), 4)
            for group in equal_queues:
                point, = group["points"]
                sizes = {policy["queue"]["rows_in_review"]["count"]
                         for policy in point["policies"].values()}
                self.assertEqual(sizes, {min(point["slots"], point["eligible_benign_verdicts"])})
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

            abstention_path = Path(directory) / "abstentions.json"
            abstention_command = [sys.executable, str(root / "examples" / "compare_abstention_review.py"),
                                  str(run), "--slots", "1", "--slots", "50",
                                  "--output", str(abstention_path)]
            subprocess.run(abstention_command, check=True, capture_output=True, text=True)
            abstention_report, = json.loads(abstention_path.read_bytes())
            self.assertEqual(abstention_report["data_mode"], "synthetic_smoke_test")
            self.assertEqual(len(abstention_report["comparisons"]), 4)
            for comparison in abstention_report["comparisons"]:
                for point in comparison["points"]:
                    for queue in point["policies"].values():
                        self.assertEqual(point["matched_slots_used"],
                                         sum(queue[key] for key in ("correct_alerts_in_review",
                                                                   "other_attacks_in_review",
                                                                   "benign_in_review")))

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
            abstention_path.unlink()
            invalid_abstention = subprocess.run(abstention_command, capture_output=True, text=True)
            self.assertNotEqual(invalid_abstention.returncode, 0)
            self.assertIn("decisions differ from frozen rejection", invalid_abstention.stderr)
            self.assertFalse(abstention_path.exists())
