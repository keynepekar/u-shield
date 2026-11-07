import json
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ushield.replay import _manifest, _split_manifest, _read_rows


class ReplayTests(unittest.TestCase):
    def linked_run(self, path):
        membership = {p: [f"{p}-0", f"{p}-1"]
                      for p in ("train", "calibration", "validation", "id_test")}
        membership["ood_attack"] = ["held"]
        metadata = {rid: {"label": label, "subtype": "benign" if label == 0 else "known"}
                    for p, ids in membership.items() if p != "ood_attack"
                    for label, rid in enumerate(ids)}
        metadata["held"] = {"label": 1, "subtype": "held"}
        split = {"schema_version": 1, "data_mode": "synthetic_smoke_test", "seed": 42,
                 "feature_schema": ["x"], "held_out_subtype": "held",
                 "membership": membership, "record_metadata": metadata}
        raw = json.dumps(split).encode()
        (path / "split_manifest.json").write_bytes(raw)
        manifest = {"schema_version": 1, "data_mode": "synthetic_smoke_test",
                    "git_commit": "fixture", "seed": 42, "feature_schema": ["x"],
                    "split_ids": membership,
                    "split_manifest_sha256": hashlib.sha256(raw).hexdigest()}
        (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (path / "predictions.csv").write_text(
            "model,evaluation,record_id,decision,probability,truth,subtype,support\n"
            "logistic,ood,held,ABSTAIN,0.5,1,held,0.1\n", encoding="utf-8")
        return manifest, split

    def test_linked_artifacts_and_digest_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            manifest, _ = self.linked_run(path)
            split = _split_manifest(path, manifest)
            self.assertEqual(len(_read_rows(path, {}, 1, split)), 1)
            with (path / "split_manifest.json").open("ab") as stream:
                stream.write(b" ")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                _split_manifest(path, manifest)

    def test_split_overlap_even_with_updated_digest_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            manifest, split = self.linked_run(path)
            split["membership"]["train"].append("held")
            raw = json.dumps(split).encode()
            (path / "split_manifest.json").write_bytes(raw)
            manifest["split_manifest_sha256"] = hashlib.sha256(raw).hexdigest()
            with self.assertRaisesRegex(ValueError, "overlapping"):
                _split_manifest(path, manifest)

    def test_unknown_fit_ids_wrong_truth_and_nonfinite_support_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            manifest, _ = self.linked_run(path)
            split = _split_manifest(path, manifest)
            original = (path / "predictions.csv").read_text(encoding="utf-8")
            for corrupt in (original.replace(",held,ABSTAIN", ",unknown,ABSTAIN"),
                            original.replace(",held,ABSTAIN", ",train-1,ABSTAIN"),
                            original.replace(",1,held,", ",0,held,"),
                            original.replace(",held,0.1", ",held,nan")):
                (path / "predictions.csv").write_text(corrupt, encoding="utf-8")
                with self.assertRaises(ValueError):
                    _read_rows(path, {}, 1, split)

    def test_entire_file_checked_before_display_despite_filter_and_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            self.linked_run(path)
            with (path / "predictions.csv").open("a", encoding="utf-8") as stream:
                stream.write("other,id,unknown,ATTACK,nan,1,known,0.1\n")
            result = subprocess.run(
                [sys.executable, "-m", "ushield.replay", directory,
                 "--model", "logistic", "--limit", "1"], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("OFFLINE DATASET REPLAY", result.stdout)

    def test_legacy_mode_and_duplicate_header_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            manifest, _ = self.linked_run(path)
            manifest.pop("schema_version")
            manifest.pop("split_manifest_sha256")
            (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            self.assertIsNone(_split_manifest(path, _manifest(path)))
            (path / "predictions.csv").write_text(
                "model,evaluation,record_id,decision,probability,probability\n"
                "m,id,a,ATTACK,0.5,0.6\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate column"):
                _read_rows(path, {}, 1)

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
