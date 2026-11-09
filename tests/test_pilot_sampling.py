import tempfile
import unittest
from pathlib import Path

from ushield.data import Record, load_csv, sample_csv
from ushield.data.audit import label_consistency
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


if __name__ == "__main__":
    unittest.main()
