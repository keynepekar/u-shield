import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from ushield.data import fixture
from ushield.data.paired import build_paired_split, validate_paired_split


class PairedSplitTests(unittest.TestCase):
    def setUp(self):
        rows, schema = fixture()
        self.rows = [replace(row, source=row.group_id) for row in rows]
        self.settings = {"feature_schema": schema, "held_out_subtype": "ddos_beta",
                         "strategy": "exploratory_file_disjoint"}

    def test_fixed_records_class_budget_and_determinism(self):
        for strategy in ("verified_capture", "exploratory_file_disjoint"):
            with self.subTest(strategy=strategy):
                options = {**self.settings, "strategy": strategy}
                arms, manifest = build_paired_split(self.rows, **options)
                self.assertEqual((arms, manifest), build_paired_split(reversed(self.rows), **options))
                held, exposed = arms["held_out"], arms["exposed"]
                for key in ("calibration", "validation", "id_test", "ood_attack"):
                    self.assertEqual(held[key], exposed[key])
                    self.assertIsNot(held[key], exposed[key])
                before, after = held["train"], exposed["train"]
                self.assertEqual(Counter(r.label for r in before), Counter(r.label for r in after))
                self.assertEqual([r for r in before if r.label == 0],
                                 [r for r in after if r.label == 0])
                self.assertTrue(all(r.subtype != "ddos_beta" for r in before))
                target_train = [r for r in after if r.subtype == "ddos_beta"]
                self.assertEqual(len(target_train), manifest["exposure"]["replacements"])
                self.assertGreater(len(target_train), 0)
                self.assertLessEqual(len(target_train), sum(r.label for r in before) // 4)
                self.assertFalse({r.source for r in target_train} & {r.source for r in held["ood_attack"]})

    def test_pair_validation_rejects_partition_and_exposure_contamination(self):
        arms, _ = build_paired_split(self.rows, **self.settings)
        target_test = arms["exposed"]["ood_attack"][0]
        target_train = next(r for r in arms["exposed"]["train"] if r.subtype == "ddos_beta")
        retained = set(arms["exposed"]["train"])
        removed = next(r for r in arms["held_out"]["train"] if r not in retained)
        cases = (
            ("exposed", "ood_attack", target_test, replace(target_test, record_id="other-test"),
             "paired ood_attack records differ"),
            ("exposed", "train", target_train, replace(target_train, source=target_test.source),
             "source file crosses partitions"),
            ("exposed", "train", target_train, replace(target_train, features=target_test.features),
             "feature twin crosses partitions"),
            ("held_out", "train", removed, target_train, "held-out subtype isolation"),
            ("held_out", "train", removed, replace(removed, features=target_train.features),
             "exposure feature twin"),
        )
        for arm, partition, before, after, error in cases:
            with self.subTest(error=error):
                altered = {**arms, arm: {**arms[arm], partition: [
                    after if r == before else r for r in arms[arm][partition]]}}
                with self.assertRaisesRegex(ValueError, error):
                    validate_paired_split(altered, **self.settings)

    def test_rejects_infeasible_exposure_and_removes_target_test_twins(self):
        _, manifest = build_paired_split(self.rows, **self.settings)
        sources = manifest["target_test_groups"], manifest["exposure_pool_groups"]
        test = next(r for r in self.rows if r.source == sources[0][0])
        pool = next(r for r in self.rows if r.source == sources[1][0])
        contaminated = [replace(r, features=test.features) if r == pool else r for r in self.rows]
        arms, manifest = build_paired_split(contaminated, **self.settings)
        self.assertEqual(manifest["exposure"]["pool_test_twins_excluded"], 1)
        self.assertNotIn(pool.record_id, manifest["membership"]["exposed"]["train"])
        self.assertIn(test, arms["held_out"]["ood_attack"])

        single_source = [r for r in self.rows if r.subtype != "ddos_beta" or r.source == test.source]
        with self.assertRaisesRegex(ValueError, "at least two target groups"):
            build_paired_split(single_source, **self.settings)
        all_twins = [replace(r, features=test.features) if r.subtype == "ddos_beta" else r
                     for r in self.rows]
        with self.assertRaisesRegex(ValueError, "exposure budget"):
            build_paired_split(all_twins, **self.settings)

    def test_pair_validation_rejects_excess_exposure(self):
        arms, manifest = build_paired_split(self.rows, **self.settings)
        train = arms["exposed"]["train"]
        self.assertEqual(manifest["exposure"]["replacements"], 1)
        known_attack = next(r for r in train if r.label == 1 and r.subtype != "ddos_beta")
        additional = next(r for r in self.rows if r.source in manifest["exposure_pool_groups"]
                          and r not in train)
        train[train.index(known_attack)] = additional
        with self.assertRaisesRegex(ValueError, "exposure budget"):
            validate_paired_split(arms, **self.settings)

    def test_cli_exports_synthetic_plan_to_new_file_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "paired.json"
            command = [sys.executable, "-m", "ushield.data", "paired-fixture", "--output", str(path)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            raw = path.read_bytes()
            plan = json.loads(raw)
            self.assertEqual(plan["artifact"], "paired_split_plan")
            self.assertEqual(plan["data_mode"], "synthetic_smoke_test")
            self.assertEqual(plan["membership"]["held_out"]["ood_attack"],
                             plan["membership"]["exposed"]["ood_attack"])
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(path.read_bytes(), raw)
