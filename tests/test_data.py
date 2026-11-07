import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path, PurePosixPath

from ushield.data import (Record, build_split, feature_hash, fixture, load_csv,
                          model_inputs, validate_split, write_fixture)
from ushield.data.audit import audit_csvs, pilot_members, prepare_pilot
from ushield.data.core import sha256_file


class SplitTests(unittest.TestCase):
    def setUp(self):
        self.rows, self.schema = fixture()

    def split(self, rows=None, **kw):
        return build_split(self.rows if rows is None else rows,
                           feature_schema=self.schema, held_out_subtype="ddos_beta", **kw)

    def test_fixture_accounting_and_isolation(self):
        splits, manifest = self.split()
        self.assertEqual(manifest["exclusion_counts"],
                         {"invalid_features": 1, "held_out_feature_collision": 1})
        included = {r.record_id for rows in splits.values() for r in rows}
        self.assertNotIn("known-ood-twin", included)
        self.assertEqual(len(included) + len(manifest["exclusions"]), len(self.rows))
        for p, rows in splits.items():
            self.assertTrue(all((r.subtype == "ddos_beta") == (p == "ood_attack") for r in rows))
            if p != "ood_attack":
                self.assertEqual({r.label for r in rows}, {0, 1})
        self.assertTrue(validate_split(splits, held_out_subtype="ddos_beta",
                                      feature_schema=self.schema))
        twin_partition = [p for p, rows in splits.items()
                          if any(r.record_id == "benign-duplicate" for r in rows)][0]
        self.assertIn("benign-0-0", {r.record_id for r in splits[twin_partition]})

    def test_deterministic_even_if_input_reordered(self):
        a, ma = self.split()
        b, mb = self.split(list(reversed(self.rows)))
        self.assertEqual(ma, mb)
        self.assertEqual(a, b)
        self.assertNotEqual(ma["membership"], self.split(seed=9)[1]["membership"])

    def test_features_only(self):
        splits, _ = self.split()
        x, y = model_inputs(splits["train"])
        self.assertTrue(all(len(row) == 3 and all(isinstance(v, float) for v in row) for row in x))
        self.assertEqual(set(y), {0, 1})
        with self.assertRaises(ValueError):
            model_inputs([Record("bad", (math.inf,), 0, "benign")])

    def test_numeric_aliases_and_invalid_values(self):
        self.assertEqual(feature_hash((0, 1, 2)), feature_hash((-0.0, 1.0, 2.0)))
        for bad in ((math.nan,), (math.inf,), (), ("bad",)):
            with self.assertRaises(ValueError):
                feature_hash(bad)

    def test_unverified_capture_refused_and_exploratory_explicit(self):
        rows = [replace(r, group_verified=False) for r in self.rows]
        with self.assertRaisesRegex(ValueError, "independently verified"):
            self.split(rows)
        splits, m = self.split(rows, strategy="exploratory_feature_hash")
        self.assertTrue(m["limitations"])
        self.assertTrue(validate_split(splits, feature_schema=self.schema,
                                      held_out_subtype="ddos_beta",
                                      strategy="exploratory_feature_hash"))

    def test_public_candidate_labels_refused(self):
        with self.assertRaisesRegex(ValueError, "verified source labels"):
            self.split(data_mode="measured_public_dataset")

    def test_public_metadata_evidence_and_hash_contract(self):
        # Artificial inputs exercise the public gate; no public scores are produced.
        sources = []
        rows = []
        for i, r in enumerate(self.rows):
            digest = f"{i:064x}"
            source = f"test-only-{i}.csv"
            rows.append(replace(r, source=source, record_id=f"{digest}:2"))
            sources.append({"path": source, "sha256": digest, "label": r.label,
                            "subtype": r.subtype, "label_verified": True,
                            "label_evidence": "synthetic test declaration only",
                            "group_verified": True, "group_id": r.group_id,
                            "group_evidence": "synthetic test declaration only"})
        self.split(rows, data_mode="measured_public_dataset", sources=sources)
        sources[0]["group_evidence"] = ""
        with self.assertRaisesRegex(ValueError, "group evidence"):
            self.split(rows, data_mode="measured_public_dataset", sources=sources)
        self.split(rows, data_mode="measured_public_dataset", sources=sources,
                   strategy="exploratory_feature_hash")
        sources[0]["sha256"] = "different"
        with self.assertRaisesRegex(ValueError, "source SHA"):
            self.split(rows, data_mode="measured_public_dataset", sources=sources,
                       strategy="exploratory_feature_hash")

    def test_missing_class_or_held_out_refused(self):
        for rows in ([r for r in self.rows if r.label == 1],
                     [r for r in self.rows if r.subtype != "ddos_beta"]):
            with self.assertRaises(ValueError):
                self.split(rows)

    def test_duplicate_ids_and_metadata_features_refused(self):
        with self.assertRaisesRegex(ValueError, "duplicate record_id"):
            self.split(self.rows + [self.rows[0]])
        with self.assertRaisesRegex(ValueError, "provenance"):
            build_split(self.rows, feature_schema=["label", "a", "b"], held_out_subtype="ddos_beta")

    def test_leaks_in_supplied_partition_rejected(self):
        original, _ = self.split()
        for kind in ("group", "feature", "ood"):
            splits = {p: list(rows) for p, rows in original.items()}
            train, validation = splits["train"][0], splits["validation"][0]
            if kind == "group":
                splits["validation"][0] = replace(validation, group_id=train.group_id)
            elif kind == "feature":
                splits["validation"][0] = replace(validation, features=train.features)
            else:
                held = splits["ood_attack"].pop()
                splits["train"].append(held)
            with self.assertRaises(ValueError):
                validate_split(splits, held_out_subtype="ddos_beta", feature_schema=self.schema)

    def test_group_components_joined_by_features(self):
        # A feature twin in another capture joins both complete groups.
        twin = replace(self.rows[0], record_id="cross-group-twin",
                       group_id="benign-capture-1")
        splits, _ = self.split(self.rows + [twin])
        locations = {r.group_id: p for p, rs in splits.items() for r in rs}
        self.assertEqual(locations["benign-capture-0"], locations["benign-capture-1"])

    def test_mixed_capture_buckets_cover_all_known_classes(self):
        rows = []
        for group in range(3):
            for label in (0, 1):
                for kind in ("mixed", "pure"):
                    rid = f"{kind}-{group}-{label}"
                    rows.append(Record(rid, (len(rows),), label,
                                       "benign" if label == 0 else "known",
                                       f"mixed-{group}" if kind == "mixed" else rid, True))
        rows.append(Record("held", (99,), 1, "held", "held-group", True))
        splits, _ = build_split(rows, feature_schema=["x"], held_out_subtype="held")
        self.assertTrue(all({r.label for r in rs} == {0, 1}
                            for p, rs in splits.items() if p != "ood_attack"))

    def test_held_capture_known_rows_excluded(self):
        held = next(r for r in self.rows if r.subtype == "ddos_beta")
        shared = replace(self.rows[0], record_id="shared-capture", group_id=held.group_id)
        _, m = self.split(self.rows + [shared])
        self.assertIn({"record_id": "shared-capture", "reason": "held_out_capture_group"},
                      m["exclusions"])

    def test_conflicting_known_labels_excluded(self):
        conflict = Record("conflicting-row", self.rows[0].features, 1, "ddos_alpha",
                          "conflict-group", True)
        _, m = self.split(self.rows + [conflict])
        reasons = {e["record_id"]: e["reason"] for e in m["exclusions"]}
        self.assertEqual(reasons["conflicting-row"], "label_conflict")
        self.assertEqual(reasons["benign-0-0"], "label_conflict")

    def test_fixture_cli_reproducible_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a", Path(tmp) / "b"
            for output in (first, second):
                subprocess.run([sys.executable, "-m", "ushield.data", "fixture", "--output", str(output)],
                               check=True, capture_output=True)
            for name in ("split_manifest.json", "records.csv"):
                self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())
            with self.assertRaises(FileExistsError):
                write_fixture(first)


class LoaderAuditTests(unittest.TestCase):
    def test_loader_ids_schema_and_invalid_reporting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "file.csv"
            path.write_text("a,b\n1,2\nNaN,2\nbad,2\n", encoding="utf-8")
            rows, source = load_csv(path, source="sub/file.csv", label=0, subtype="benign")
            self.assertEqual(rows[0].record_id, sha256_file(path) + ":2")
            self.assertEqual(source["feature_schema"], ["a", "b"])
            self.assertTrue(math.isnan(rows[1].features[0]))
            self.assertTrue(math.isnan(rows[2].features[0]))
            with self.assertRaisesRegex(ValueError, "schema/order"):
                load_csv(path, source="f", label=0, subtype="benign", expected_schema=["b", "a"])
            path.write_text("a,b\n1\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "column count"):
                load_csv(path, source="f", label=0, subtype="benign")

    def test_audit_invalid_repeats_pairs_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.csv").write_text("a,b\n0,1\n-0.0,1.0\nnan,2\nbad,2\n1\n", encoding="utf-8")
            (root / "b.csv").write_text("a,b\n0.0,1\n3,4\n", encoding="utf-8")
            sources = [{"path": name, "sha256": sha256_file(root / name),
                        "size_bytes": (root / name).stat().st_size, "label": 0}
                       for name in ("a.csv", "b.csv")]
            manifest = {"sources": sources}
            report = audit_csvs(root, manifest, root / "out")
            self.assertEqual(report["rows"], 7)
            self.assertEqual(report["invalid_rows"], 3)
            self.assertEqual(report["within_file_exact_repeat_rows"], 1)
            self.assertEqual(report["global_exact_repeat_rows"], 2)
            self.assertEqual(report["cross_file_pairs"][0]["shared_distinct_vectors"], 1)
            self.assertEqual(report["cross_file_pairs"][0]["matching_row_pairs"], 2)
            with (root / "out" / "invalid_rows.csv").open(newline="", encoding="utf-8") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 3)
            self.assertEqual(json.loads((root / "out" / "audit.json").read_text())["feature_count"], 2)
            (root / "b.csv").write_text("a,b\n9,9\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "size/hash mismatch"):
                audit_csvs(root, manifest, root / "out2")
            sources[0]["path"] = "../outside.csv"
            with self.assertRaisesRegex(ValueError, "leaves raw_root"):
                audit_csvs(root, manifest, root / "out3")

    def test_archive_gate_and_pilot_selection(self):
        names = [n for n, _, _ in pilot_members()]
        self.assertEqual(len(names), 16)
        self.assertEqual(len(set(names)), 16)
        self.assertTrue(all(PurePosixPath(n).parent.name != "DoS-SYN_Flood" for n in names))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.zip"
            path.write_bytes(b"wrong archive")
            target = Path(tmp) / "raw"
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                prepare_pilot(path, target)
            self.assertFalse(target.exists())

    def test_extract_matching_files_and_refuse_differing_files(self):
        import zipfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive_path = root / "test.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                for name, _, _ in pilot_members():
                    archive.writestr(name, "a,b\n1,2\n")
            raw = root / "raw"
            existing = raw / "Benign_Final" / "BenignTraffic.pcap.csv"
            existing.parent.mkdir(parents=True)
            existing.write_bytes(b"different local data")
            with patch("ushield.data.audit.ARCHIVE_SHA256", sha256_file(archive_path)):
                with self.assertRaisesRegex(ValueError, "differs from archive"):
                    prepare_pilot(archive_path, raw)
                self.assertEqual(existing.read_bytes(), b"different local data")
                existing.write_bytes(b"a,b\n1,2\n")
                manifest = prepare_pilot(archive_path, raw)
                self.assertEqual(len(manifest["sources"]), 16)
                self.assertTrue(all(not s["label_verified"] for s in manifest["sources"]))
                self.assertFalse((raw / "pilot_sources.json").exists())
                with self.assertRaises(FileExistsError):
                    prepare_pilot(archive_path, raw)


if __name__ == "__main__":
    unittest.main()
