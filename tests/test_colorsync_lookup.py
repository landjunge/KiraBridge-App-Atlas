import unittest
from pathlib import Path
from appatlas import package, pathway


class ProfileLookup(unittest.TestCase):
    def test_names(self):
        item = package.read(Path(__file__).resolve().parents[1] /
                            "dist/macos/macos.com.apple.colorsyncutility-2.kbcard")
        for name in ("ColorSync Utility", "ColorSync-Dienstprogramm", "com.apple.ColorSyncUtility"):
            self.assertEqual(pathway.find_app([item], name), [item])
            self.assertEqual(pathway.find_action([item], "wie viele Farbkanäle")[1]["id"],
                             "components")
