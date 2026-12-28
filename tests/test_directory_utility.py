import subprocess
import sys
import unittest
from pathlib import Path


@unittest.skipUnless(sys.platform == "darwin", "Collaboration requires macOS")
class DirectoryUtility(unittest.TestCase):
    def test_bad_number_never_selects_zero(self):
        tool = Path(__file__).resolve().parents[1] / "appatlas/tools/native/accounts.js"
        for value in ("", " ", "-1", "1.5", "1e2", "1000000"):
            result = subprocess.run([tool, "user", value], capture_output=True, timeout=30)
            self.assertEqual((result.returncode, result.stdout, result.stderr.strip()),
                             (1, b"", b"not a number"))
