import subprocess
import sys
import unittest
from pathlib import Path

from appatlas import package, pathway

ROOT = Path(__file__).resolve().parents[1]


class Fonts(unittest.TestCase):
    def test_names(self):
        item = package.read(ROOT / "dist/macos/macos.com.apple.fontbook-2.kbcard")
        for name in ("Font Book", "Schriftsammlung", "com.apple.FontBook"):
            self.assertEqual(pathway.find_app([item], name), [item])

    @unittest.skipUnless(sys.platform == "darwin", "AppKit requires macOS")
    def test_missing(self):
        tool = ROOT / "appatlas/tools/native/fonts.js"
        for cmd, name, reason in [("faces", " ", "name required"),
                                  ("faces", "Gibtsnicht Sans", "no such family"),
                                  ("file-of", "Gibtsnicht-Regular", "no such font")]:
            result = subprocess.run([tool, cmd, name], capture_output=True, text=True, timeout=30)
            self.assertEqual((result.returncode, result.stdout, result.stderr.strip()),
                             (1, "", reason))
