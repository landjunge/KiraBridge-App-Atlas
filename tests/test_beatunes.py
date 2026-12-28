import os
import unittest
from pathlib import Path
from unittest.mock import patch

from appatlas.tools.beatunes import report


class WaveReport(unittest.TestCase):
    @patch.object(report.subprocess, "run")
    def test_require_wave_file_before_java(self, run):
        for path in (Path(__file__), Path(__file__).parent):
            with self.assertRaises(ValueError):
                report.report(path)
        run.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "macOS reader needs POSIX file descriptors")
    def test_only_verified_bytes_in_private_classpath(self):
        import hashlib
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            cache, target = Path(tmp) / "cache", Path(tmp) / "target"
            cache.write_bytes(b"fixture")
            self.assertFalse(report.reuse(cache, target))
            self.assertFalse(target.exists())
            with patch.object(report, "CLASS_SHA", hashlib.sha256(b"fixture").hexdigest()):
                link = Path(tmp) / "link"
                link.symlink_to(cache)
                self.assertFalse(report.reuse(link, target))
                self.assertTrue(report.reuse(cache, target))
                cache.write_bytes(b"changed")
                self.assertEqual(target.read_bytes(), b"fixture")
