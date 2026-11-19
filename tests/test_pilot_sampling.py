import tempfile
import unittest
from pathlib import Path

from ushield.data import Record, build_split, load_csv, sample_csv
from ushield.data.audit import file_label_consistency, label_consistency
from ushield.data.core import sha256_file

SCHEMA = ["ICMP", "syn_flag_number", "UDP", "Rate"]


def write_csv(path, rows):
    path.write_text("\n".join([",".join(SCHEMA), *(",".join(map(str, r)) for r in rows)]) + "\n",
                    encoding="utf-8")


class SampleTests(unittest.TestCase):
    def test_deterministic_uniform_sample_with_loader_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "flows.csv"
            write_csv(path, [(0, 1, 0, i) for i in range(50)] + [("bad", 1, 0, 1)])
            first, meta = sample_csv(path, source="flows.csv", label=1, subtype="SYN",
                                     size=10, seed=7)
            again, _ = sample_csv(path, source="flows.csv", label=1, subtype="SYN",
                                  size=10, seed=7)
            other, _ = sample_csv(path, source="flows.csv", label=1, subtype="SYN",
                                  size=10, seed=8)
            self.assertEqual(first, again)
            self.assertNotEqual([r.record_id for r in first], [r.record_id for r in other])
            self.assertEqual((meta["rows_total"], meta["rows_sampled"]), (51, 10))
            loaded = {r.record_id: r for r in load_csv(path, source="flows.csv", label=1,
                                                       subtype="SYN")[0]}
            for record in first:  # same IDs and parsed values (NaN for invalid) as the loader
                self.assertEqual(repr(record.features), repr(loaded[record.record_id].features))
            self.assertEqual([r.record_id for r in first],
                             sorted((r.record_id for r in first),
                                    key=lambda rid: int(rid.split(":")[1])))
            everything, _ = sample_csv(path, source="flows.csv", label=1, subtype="SYN",
                                       size=1000, seed=7)
            self.assertEqual(len(everything), 51)

    def test_hash_schema_and_size_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "flows.csv"
            write_csv(path, [(1, 0, 0, 3)])
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                sample_csv(path, source="f", label=1, subtype="ICMP", size=1, seed=1,
                           expected_sha256="0" * 64)
            with self.assertRaisesRegex(ValueError, "schema"):
                sample_csv(path, source="f", label=1, subtype="ICMP", size=1, seed=1,
                           expected_schema=list(reversed(SCHEMA)))
            for size in (0, True, 1.5):
                with self.assertRaises(ValueError):
                    sample_csv(path, source="f", label=1, subtype="ICMP", size=size, seed=1)
            self.assertEqual(sample_csv(path, source="f", label=1, subtype="ICMP", size=1,
                                        seed=1, expected_sha256=sha256_file(path))[1]["rows_total"], 1)


class LabelConsistencyTests(unittest.TestCase):
    def rows(self, subtype, vector, n=10):
        return [Record(f"{subtype}-{i}", vector, int(subtype != "benign"), subtype)
                for i in range(n)]

    def consistent(self):
        return {"benign": self.rows("benign", (0.0, 0.0, 0.2, 5.0)),
                "ICMP": self.rows("ICMP", (1.0, 0.0, 0.0, 9.0)),
                "SYN": self.rows("SYN", (0.0, 1.0, 0.0, 9.0)),
                "UDP": self.rows("UDP", (0.0, 0.0, 1.0, 9.0))}

    def test_passes_when_folders_match_their_protocol(self):
        report = label_consistency(self.consistent(), SCHEMA)
        self.assertTrue(report["passed"])
        self.assertEqual(report["by_subtype"]["ICMP"]["means"]["ICMP"], 1.0)

    def test_swapped_or_mixed_folders_fail(self):
        swapped = self.consistent()
        swapped["ICMP"], swapped["UDP"] = (self.rows("ICMP", (0.0, 0.0, 1.0, 9.0)),
                                           self.rows("UDP", (1.0, 0.0, 0.0, 9.0)))
        with self.assertRaisesRegex(ValueError, "consistency"):
            label_consistency(swapped, SCHEMA)
        flooded_benign = self.consistent()
        flooded_benign["benign"] = self.rows("benign", (0.0, 0.95, 0.0, 9.0))
        with self.assertRaisesRegex(ValueError, "benign"):
            label_consistency(flooded_benign, SCHEMA)
        invalid_only = self.consistent()
        invalid_only["SYN"] = self.rows("SYN", (float("nan"),) * 4)
        with self.assertRaisesRegex(ValueError, "no valid"):
            label_consistency(invalid_only, SCHEMA)



class FileDisjointSplitTests(unittest.TestCase):
    def records(self):
        rows = []
        for subtype, label, centre in (("benign", 0, 0.0), ("alpha", 1, 5.0), ("beta", 1, 9.0)):
            for f in range(4):
                for i in range(6):
                    rows.append(Record(f"{subtype}{f}-{i}", (centre + f, float(i), 1.0),
                                       label, subtype, None, False, f"{subtype}/{f}.csv"))
        # (5, 0, 1) is alpha0-0's vector; repeated in alpha/0 and alpha/1 it would cross
        # partitions, so all three rows carrying it are excluded.
        rows.append(Record("alpha0-twin", (5.0, 0.0, 1.0), 1, "alpha", None, False, "alpha/0.csv"))
        rows.append(Record("alpha1-twin", (5.0, 0.0, 1.0), 1, "alpha", None, False, "alpha/1.csv"))
        return rows

    def split(self, seed=42, rows=None):
        return build_split(self.records() if rows is None else rows, feature_schema=["a", "b", "c"],
                           held_out_subtype="beta", seed=seed,
                           strategy="exploratory_file_disjoint")

    def test_each_known_file_stays_whole_and_twins_are_excluded(self):
        splits, manifest = self.split()
        self.assertEqual(manifest["exclusion_counts"], {"cross_file_feature_twin": 3})
        excluded = {e["record_id"] for e in manifest["exclusions"]}
        self.assertEqual(excluded, {"alpha0-0", "alpha0-twin", "alpha1-twin"})
        homes = {}
        for partition, rows in splits.items():
            for r in rows:
                self.assertEqual(homes.setdefault(r.source, partition), partition)
            if partition != "ood_attack":
                self.assertEqual({r.label for r in rows}, {0, 1})
                self.assertEqual({r.subtype for r in rows}, {"benign", "alpha"})
        self.assertEqual({r.subtype for r in splits["ood_attack"]}, {"beta"})
        self.assertEqual(manifest["group_strategy"], "exploratory_file_disjoint")
        self.assertTrue(manifest["limitations"])

    def test_seeded_file_assignment(self):
        first = self.split(seed=42)[1]["membership"]
        self.assertEqual(first, self.split(seed=42)[1]["membership"])
        self.assertTrue(any(self.split(seed=s)[1]["membership"] != first for s in range(1, 6)))

    def test_too_few_files_refused(self):
        rows = [r for r in self.records() if r.source != "benign/3.csv"]
        with self.assertRaisesRegex(ValueError, "both classes"):
            self.split(rows=rows)


class FileLabelConsistencyTests(unittest.TestCase):
    def test_full_files_checked_against_their_subtype(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            contents = {"icmp.csv": (1, 0, 0, 5), "syn.csv": (0, 1, 0, 5), "udp.csv": (0, 0, 1, 5),
                        "benign.csv": (0, 0, 0.2, 5)}
            for name, row in contents.items():
                write_csv(root / name, [row] * 5 + [("bad", 0, 0, 0)])
            subtypes = {"icmp.csv": "ICMP", "syn.csv": "SYN", "udp.csv": "UDP",
                        "benign.csv": "benign"}

            def sources(mapping):
                return [{"path": name, "subtype": subtype, "sha256": sha256_file(root / name),
                         "size_bytes": (root / name).stat().st_size}
                        for name, subtype in mapping.items()]
            report = file_label_consistency(root, sources(subtypes))
            self.assertTrue(report["passed"])
            self.assertEqual({f["invalid_rows"] for f in report["files"]}, {1})
            swapped = dict(subtypes, **{"icmp.csv": "UDP", "udp.csv": "ICMP"})
            report = file_label_consistency(root, sources(swapped))
            self.assertFalse(report["passed"])
            self.assertEqual(len([f for f in report["files"] if not f["passed"]]), 2)
            tampered = sources(subtypes)
            tampered[0]["sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "mismatch"):
                file_label_consistency(root, tampered)
            tampered[0]["path"] = "../outside.csv"
            with self.assertRaisesRegex(ValueError, "leaves raw_root"):
                file_label_consistency(root, tampered)

if __name__ == "__main__":
    unittest.main()
