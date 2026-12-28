import subprocess
import sys
import unittest
from pathlib import Path


@unittest.skipUnless(sys.platform == "darwin", "Dictionary Services requires macOS")
class DictionaryErrors(unittest.TestCase):
    def test_invalid_queries(self):
        tool = Path(__file__).resolve().parents[1] / "appatlas/tools/native/dictionary.js"
        for word, reason in [("  ", "word required"), ("qqxzzvq", "no definition")]:
            result = subprocess.run([tool, "define", word], text=True, capture_output=True,
                                    timeout=30)
            self.assertEqual((result.returncode, result.stdout, result.stderr.strip()),
                             (1, "", reason))
