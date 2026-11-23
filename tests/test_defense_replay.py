"""Keep the bundled offline replay in sync with its measured aggregates."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


DEMO = Path(__file__).resolve().parents[1] / "demo"


class DefenseReplayTests(unittest.TestCase):
    def test_standalone_html_matches_renderer(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.html"
            subprocess.run([sys.executable, str(DEMO / "render.py"), "--output", str(path)], check=True)
            actual = path.read_text(encoding="utf-8")
        expected = (DEMO / "index.html").read_text(encoding="utf-8")
        self.assertEqual(actual, expected)
        self.assertNotIn("record_id", actual)

    def test_mixed_policies_count_the_same_cohort(self):
        data = json.loads((DEMO / "replay-data.json").read_text(encoding="utf-8"))
        icmp = data["icmp"]
        for groups in icmp["explore"].values():
            for group in groups:
                self.assertEqual(sum(group["verdicts"]), group["n"])
                self.assertEqual(sum(group["uncertainty"]), group["n"])
                self.assertLessEqual(group["n"], group["available"])
        for groups in icmp["mix"].values():
            for group in groups:
                self.assertEqual(sum(group["no_rejection"]), group["n"])
                self.assertEqual(sum(group["sl_support"]), group["n"])
        for explore, mixed in zip(icmp["explore"]["all"], icmp["mix"]["all"]):
            self.assertEqual(explore["n"], mixed["n"])
            self.assertEqual(explore["verdicts"], mixed["sl_support"])
