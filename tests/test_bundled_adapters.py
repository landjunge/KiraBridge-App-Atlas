"""Check the distributed Mac archives against the very drivers shipped with Atlas."""

import hashlib
import unittest
from pathlib import Path

from appatlas import logic_adapter, logic_keys, notes_adapter, package, safari_adapter, status

DIST = Path(__file__).resolve().parents[1] / "dist" / "macos"


class BundledAdapters(unittest.TestCase):
    def test_exact_package_set_and_hashes(self):
        actual = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in DIST.glob("*.kbcard")}
        lines = (DIST / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        expected = {name: digest for digest, name in (line.split() for line in lines)}
        self.assertEqual(len(expected), len(lines))
        self.assertEqual(actual, expected)

    def test_native_receipts_match_the_supplied_drivers(self):
        for suffix, driver, count in (("notes.text", notes_adapter, 18),
                                      ("safari.tabs", safari_adapter, 7),
                                      ("logic10.live", logic_adapter, 51),
                                      ("logic10.keys", logic_keys, 3)):
            with self.subTest(suffix=suffix):
                path, = DIST.glob(f"macos.com.apple.{suffix}-*.kbcard")
                item = package.read(path)
                card, receipts = item["card"], item["receipts"]
                self.assertEqual(len(card["actions"]), count)
                self.assertEqual(status.missing_evidence(card, receipts), [])
                self.assertEqual({r["adapter"]["sha256"] for r in receipts}, {driver.fingerprint()})
                self.assertEqual({r["adapter"]["adapter"] for r in receipts}, {driver.ADAPTER})
