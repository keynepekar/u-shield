import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ReplayTests(unittest.TestCase):
    def test_invalid_opinion_rejected_before_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "manifest.json").write_text(json.dumps({
                "data_mode": "synthetic_smoke_test", "git_commit": "fixture", "seed": 42,
            }), encoding="utf-8")
            (path / "predictions.csv").write_text(
                "model,evaluation,record_id,decision,probability,belief,disbelief,uncertainty,base_rate\n"
                "logistic,id,1,ABSTAIN,0.3,0.2,0.2,0.2,0.5\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, "-m", "ushield.replay", directory],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must sum to 1", result.stderr)
            self.assertNotIn("OFFLINE DATASET REPLAY", result.stdout)
