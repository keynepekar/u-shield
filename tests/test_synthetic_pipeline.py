import csv
import importlib.util
import json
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
            manifest = json.loads((first / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["data_mode"], "synthetic_smoke_test")
            splits = manifest["split_ids"]
            sets = [set(ids) for ids in splits.values()]
            self.assertEqual(sum(map(len, sets)), len(set.union(*sets)))
            with (first / "predictions.csv").open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertTrue(rows)
            self.assertTrue(all(row["evaluation"] == "ood" for row in rows
                                if row["subtype"] == "held_out"))
            self.assertTrue(all(abs(float(row["belief"]) + float(row["disbelief"])
                                    + float(row["uncertainty"]) - 1) < 1e-12
                                for row in rows))
            for model in ("logistic_regression", "random_forest"):
                benign_id = {r["record_id"] for r in rows if r["model"] == model
                             and r["evaluation"] == "id" and r["truth"] == "0"}
                benign_ood = {r["record_id"] for r in rows if r["model"] == model
                              and r["evaluation"] == "ood" and r["truth"] == "0"}
                self.assertEqual(benign_id, benign_ood)


if __name__ == "__main__":
    unittest.main()
