import tempfile
import unittest
import zipfile
from pathlib import Path

from appatlas.tools.fusion.report import report


class Fusion(unittest.TestCase):
    def test_require_matched_streams(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "Test.f3d"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("Manifest.dat", b"FusionDocType")
                archive.writestr("A/BulkStream.dat", b"data")
                archive.writestr("B/MetaStream.dat", b"meta")
            with self.assertRaises(ValueError):
                report(path)
            self.assertEqual(list(path.parent.iterdir()), [path])
