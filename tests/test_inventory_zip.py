import importlib.util
import tempfile
import unittest
import warnings
from pathlib import Path
from zipfile import ZipFile

spec = importlib.util.spec_from_file_location("inventory_zip", Path(__file__).resolve().parents[1] / "examples" / "inventory_zip.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class InventoryTests(unittest.TestCase):
    def test_members_are_sorted_and_metadata_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "fixture.zip"
            with ZipFile(archive, "w") as source:
                source.writestr("CSV/SYN/z.csv", "abc")
                source.writestr("CSV/Benign/a.CSV", "d")
                source.writestr("README.txt", "ignored")
            result = module.inventory(archive)
            self.assertEqual([row["folder"] for row in result], ["Benign", "SYN"])
            self.assertEqual(result[1]["uncompressed_bytes"], 3)
            self.assertEqual(result[1]["crc32"], "352441c2")

    def test_duplicate_member_names_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "fixture.zip"
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with ZipFile(archive, "w") as source:
                    source.writestr("CSV/a.csv", "a")
                    source.writestr("CSV/a.csv", "b")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                module.inventory(archive)


if __name__ == "__main__":
    unittest.main()
