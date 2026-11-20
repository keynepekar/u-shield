import csv
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "install the smoke extra")
class SupportVariantTests(unittest.TestCase):
    def test_blocked_kernel_preserves_multiplicity_and_nearby_distances(self):
        import numpy as np
        from ushield.compiled_support import blocked_cdist

        reference = np.asarray([[0., 0.]] * 5 + [[2., 0.], [3., 0.]])
        queries = np.asarray([[0., 0.], [1e-10, 0.], [1., 0.]])
        with patch("ushield.compiled_support.BLOCK_BYTES", 8 * len(reference)):
            np.testing.assert_allclose(blocked_cdist(reference, queries, neighbors=5),
                                       [0., 1e-10, 1.], atol=0, rtol=1e-14)

    def test_mahalanobis_on_rank_deficient_known_classes(self):
        import numpy as np
        from examples.compare_support_variants import MahalanobisSupport

        features = [[x, x, 0] for x in (-3, -2, -1, 1, 2, 3)]
        labels = [0, 0, 0, 1, 1, 1]
        support = MahalanobisSupport().fit(features, labels)
        distances = support.distances([[-2, -2, 0], [2, 2, 0], [2, -2, 0]])
        self.assertTrue(np.isfinite(distances).all())
        np.testing.assert_allclose(distances[:2], [0, 0], atol=1e-12)
        self.assertGreater(distances[-1], 0)
        with self.assertRaisesRegex(ValueError, "binary"):
            MahalanobisSupport().fit(features, [0] * 6)

    def test_by_verdict_calibrates_separately_and_accepts_boundary_ties(self):
        from examples.compare_support_variants import apply_by_verdict, fit_by_verdict

        scores = list(range(20)) * 2
        decisions = ["BENIGN"] * 20 + ["ATTACK"] * 20
        frozen = fit_by_verdict(scores, decisions)
        self.assertEqual(frozen["BENIGN"]["threshold"], 16)
        self.assertEqual(frozen["ATTACK"]["threshold"], 18)
        self.assertEqual(apply_by_verdict([16, 17, 18, 19], ["BENIGN", "BENIGN",
                                                             "ATTACK", "ATTACK"], frozen),
                         ["BENIGN", "ABSTAIN", "ATTACK", "ABSTAIN"])
        with self.assertRaisesRegex(ValueError, "both predicted verdicts"):
            fit_by_verdict([0], ["ATTACK"])

    def test_cdist_cli_pairs_with_exact_on_the_smoke_fixture(self):
        from ushield.evaluation.evaluate import metrics_document, recompute

        examples = Path(__file__).resolve().parents[1] / "examples"
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / method for method in ("exact", "cdist")]
            for path in paths:
                subprocess.run([sys.executable, str(examples / "synthetic_pipeline.py"),
                                "--output", str(path), "--support", path.name, "--profile"],
                               check=True, capture_output=True, text=True)
            output = Path(directory) / "comparison.json"
            command = [sys.executable, str(examples / "compare_support.py"), *map(str, paths),
                       "--require-identical-verdicts", "--output", str(output)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            exact, compiled = json.loads(output.read_text(encoding="utf-8"))["reports"]
            self.assertEqual(compiled["support"]["method"], "cdist")
            self.assertEqual(compiled["metrics"], exact["metrics"])
            for evaluations in compiled["support_verdict_disagreements_with_exact"].values():
                self.assertEqual(evaluations, {"id": 0, "ood": 0})

            # A different cutoff can yield internally valid metrics and different verdicts.
            prediction_path = paths[1] / "predictions.csv"
            with prediction_path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            forest_support = [row for row in rows if row["model"] == "random_forest"
                              and row["policy"] == "sl_support"]
            for row in forest_support:
                row["decision"] = "ABSTAIN"
            with prediction_path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            manifest_path = paths[1] / "manifest.json"
            manifest = json.loads(manifest_path.read_bytes())
            frozen = manifest["frozen_policies"]
            frozen["random_forest"]["policies"]["sl_support"]["threshold"] = (
                min(float(row["rejection_score"]) for row in forest_support) - 1)
            manifest["frozen_policies_sha256"] = hashlib.sha256(
                json.dumps(frozen, sort_keys=True, allow_nan=False).encode()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            _, results = recompute(paths[1])
            (paths[1] / "metrics.json").write_text(json.dumps(metrics_document(manifest, results)),
                                                   encoding="utf-8")
            output.unlink()
            mismatch = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(mismatch.returncode, 1)
            self.assertIn("verdicts differ", mismatch.stderr)
            self.assertTrue(output.is_file())
