"""Keep the bundled offline replay in sync with its measured aggregates."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


PRESENTATION = Path(__file__).resolve().parents[1] / "Présentation"
DEMO = PRESENTATION / "Demo"


class DefenseReplayTests(unittest.TestCase):
    def test_standalone_html_matches_renderer(self):
        output = subprocess.check_output(
            [sys.executable, str(DEMO / "demo.py"), "--public", "--render-only"],
            text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"},
        )
        actual = Path(output.strip()).read_text(encoding="utf-8")
        expected = (PRESENTATION / "Soutenance" / "Replay CICIoT2023.html").read_text(encoding="utf-8")
        self.assertEqual(actual, expected)
        self.assertNotIn("record_id", actual)

    def test_mixed_policies_count_the_same_cohort(self):
        data = json.loads((DEMO / "public-replay-aggregates.json").read_text(encoding="utf-8"))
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
