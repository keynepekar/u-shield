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
    def test_public_pilot_rejects_invalid_budget_before_opening_sources(self):
        script = Path(__file__).resolve().parents[1] / "examples" / "public_pilot.py"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "run"
            result = subprocess.run([sys.executable, str(script), "--held-out", "ICMP",
                                     "--sources", str(root / "missing.json"), "--output", str(output),
                                     "--support-budget", "101", "10"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("support budget percentage must be in [0, 100]", result.stderr)
            self.assertFalse(output.exists())

    def test_optional_support_budget_freezes_caps_and_reuses_the_support_score(self):
        script = Path(__file__).resolve().parents[1] / "examples" / "synthetic_pipeline.py"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "guarded"
            subprocess.run([sys.executable, str(script), "--output", str(output),
                            "--support-budget", "2", "10"],
                           check=True, capture_output=True, text=True)
            manifest = json.loads((output / "manifest.json").read_bytes())
            self.assertEqual(manifest["threshold_partition"], "validation")
            policy = "sl_support_budget"
            for model in manifest["frozen_policies"].values():
                caps = model["policies"][policy]["validation_budget"]
                self.assertEqual((caps["correct_alerts"]["max_pct"], caps["benign"]["max_pct"]), (2, 10))
                self.assertTrue(all(v["withheld"] <= v["max_count"] for v in caps.values()))
            with (output / "predictions.csv").open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            group = lambda name: {
                (r["model"], r["evaluation"], r["record_id"]): r["rejection_score"]
                for r in rows if r["policy"] == name
            }
            self.assertTrue(group(policy))
            self.assertEqual(group(policy), group("sl_support"))
            result = subprocess.run([sys.executable, "-m", "ushield.evaluation", str(output)],
                                    check=True, capture_output=True, text=True)
            self.assertIn("metrics.json: matches recomputation", result.stdout)

    def test_paired_arms_use_standard_evaluation_and_replay(self):
        from ushield.data import fixture
        from ushield.data.paired import build_paired_split
        from ushield.evaluation.evaluate import check_metrics_file, recompute
        from ushield.evaluation.run import run_policies

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, schema = fixture()
            arms, plan = build_paired_split(records, feature_schema=schema,
                                           held_out_subtype="ddos_beta")
            plan_path = root / "plan.json"
            raw = json.dumps(plan).encode()
            plan_path.write_bytes(raw)
            fingerprint = hashlib.sha256(raw).hexdigest()
            for arm, partitions in arms.items():
                model_rows = {p: [{"id": r.record_id, "x": r.features, "y": r.label,
                                   "subtype": r.subtype} for r in rows]
                              for p, rows in partitions.items()}
                metadata = {r.record_id: {"label": r.label, "subtype": r.subtype}
                            for rows in partitions.values() for r in rows}
                split = {**plan, "membership": plan["membership"][arm], "record_metadata": metadata}
                output = root / arm
                run_policies(model_rows, split, seed=42, output=output,
                             data_mode="synthetic_smoke_test", description="Paired artifact check.",
                             extra_manifest={"paired_arm": arm, "paired_plan_sha256": fingerprint})
                manifest, results = recompute(output)
                check_metrics_file(output, results)
                self.assertEqual(manifest["paired_arm"], arm)
                for module in ("ushield.evaluation", "ushield.replay"):
                    result = subprocess.run([sys.executable, "-m", module, str(output)],
                                            check=True, capture_output=True, text=True)
                    self.assertIn(f"paired_arm={arm} ood=shared_target_test", result.stdout)

            exposed = root / "exposed"
            plan_path.unlink()
            with self.assertRaises(FileNotFoundError):
                recompute(exposed)
            plan_path.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "paired plan SHA-256 mismatch"):
                recompute(exposed)

            plan["membership"]["held_out"]["id_test"] = ["other-test"]
            altered = json.dumps(plan).encode()
            plan_path.write_bytes(altered)
            manifest = json.loads((exposed / "manifest.json").read_text(encoding="utf-8"))
            manifest["paired_plan_sha256"] = hashlib.sha256(altered).hexdigest()
            (exposed / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must share calibration, validation and test"):
                recompute(exposed)

    def test_run_without_git_fails_before_generating_artifacts(self):
        from unittest.mock import patch

        from ushield.evaluation.run import run_policies

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            with patch("ushield.evaluation.run._git", return_value=None):
                with self.assertRaisesRegex(ValueError, "requires a Git checkout"):
                    run_policies({}, {}, seed=42, output=output,
                                 data_mode="synthetic_smoke_test", description="test")
            self.assertFalse(output.exists())

    def test_support_scores_validation_and_shared_benign_once(self):
        from examples.synthetic_pipeline import generate
        from ushield.evaluation.run import run_policies
        from ushield.support import NeighborSupport

        class RecordingSupport(NeighborSupport):
            def __init__(self):
                super().__init__()
                self.batches = []

            def distances(self, rows):
                self.batches.append(list(rows))
                return super().distances(rows)

        support = RecordingSupport()
        splits, split_manifest = generate(42)
        with tempfile.TemporaryDirectory() as directory:
            run_policies(splits, split_manifest, seed=42, output=Path(directory) / "run",
                         data_mode="synthetic_smoke_test", description="Support pass check.",
                         support=support)
        self.assertEqual(support.batches, [
            [row["x"] for row in splits[partition]]
            for partition in ("validation", "id_test", "ood_attack")
        ])

    def test_optional_histogram_model_and_profile(self):
        script = Path(__file__).resolve().parents[1] / "examples" / "synthetic_pipeline.py"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "boosted"
            subprocess.run([sys.executable, str(script), "--output", str(output),
                            "--hist-gradient-boosting", "--profile"],
                           check=True, capture_output=True, text=True)
            model = "hist_gradient_boosting"
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertFalse(manifest["classifier_settings"][model]["early_stopping"])
            self.assertEqual(manifest["threshold_partition"], "validation")
            profile = json.loads((output / "profile.json").read_text(encoding="utf-8"))
            self.assertEqual(set(profile["models"]), set(manifest["classifier_settings"]))
            self.assertEqual(profile["native_thread_limit"], 1)
            self.assertGreaterEqual(profile["models"][model]["fit_and_calibration"], 0)
            result = subprocess.run([sys.executable, "-m", "ushield.evaluation", str(output)],
                                    check=True, capture_output=True, text=True)
            self.assertIn(model, result.stdout)
            self.assertIn("metrics.json: matches recomputation", result.stdout)

    def test_recompute_rejects_incomplete_or_malformed_prediction_exports(self):
        from examples.synthetic_pipeline import generate
        from ushield.evaluation.evaluate import recompute
        from ushield.evaluation.run import run_policies

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            splits, split_manifest = generate(42)
            run_policies(splits, split_manifest, seed=42, output=output,
                         data_mode="synthetic_smoke_test", description="Artifact validation check.")
            (output / "metrics.json").unlink()
            _, results = recompute(output)
            self.assertIn("random_forest", results)
            path = output / "predictions.csv"
            with path.open(newline="", encoding="utf-8") as stream:
                header, *rows = csv.reader(stream)
            model, policy, evaluation, record_id = (
                header.index(field) for field in ("model", "policy", "evaluation", "record_id"))
            by_id = [row for row in rows if row[record_id] != rows[0][record_id]]
            by_policy = [row for row in rows if row[policy] != rows[0][policy]]
            by_model = [row for row in rows if row[model] != rows[0][model]]
            by_evaluation = [row for row in rows if row[evaluation] != rows[0][evaluation]]
            corrupt_subtype = rows[0].copy()
            corrupt_subtype[header.index("subtype")] = "different-subtype"
            cases = (
                (header, by_id, "expected .* predictions"),
                (header, by_policy, "policies differ"),
                (header, by_model, "models differ"),
                (header, by_evaluation, "missing prediction evaluations"),
                (header + ["probability"], rows, "duplicate column"),
                (header, [rows[0][:-1]], "unexpected column count"),
                (header, [corrupt_subtype, *rows[1:]], "subtype differs"),
            )
            for fields, predictions, error in cases:
                with self.subTest(error=error):
                    with path.open("w", newline="", encoding="utf-8") as stream:
                        writer = csv.writer(stream)
                        writer.writerow(fields)
                        writer.writerows(predictions)
                    with self.assertRaisesRegex(ValueError, error):
                        recompute(output)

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
            with (Path(directory) / "curves.csv").open(newline="", encoding="utf-8") as stream:
                self.assertIn("generalized_risk", next(csv.DictReader(stream)))
            report_path = Path(directory) / "coverage.json"
            subprocess.run([sys.executable, str(script.with_name("compare_coverage.py")),
                            str(first), "--output", str(report_path)],
                           check=True, capture_output=True, text=True)
            report, = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["frozen_policy_metrics"], metrics["results"])
            self.assertEqual(len(report["policy_diagnostics"]), 8)
            for item in report["policy_diagnostics"]:
                model, policy, partition = item["model"], item["policy"], item["evaluation"]
                base = metrics["results"][model]["no_rejection"][partition]["counts"]
                actual = metrics["results"][model][policy][partition]["counts"]
                costs = item["frozen_rejection_costs"]
                self.assertEqual(costs["withheld_correct_alerts"]["count"],
                                 base["detected_attacks"] - actual["detected_attacks"])
                self.assertGreaterEqual(item["augrc"], 0)
            matched = [point for point in report["matched_points"] if point["policies"]]
            self.assertTrue(matched)
            self.assertTrue(all("rejection_costs" in policy for point in matched
                                for policy in point["policies"].values()))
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
