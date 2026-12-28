import json
import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from appatlas.oracles.system import simulator_devices


class DeviceReport(unittest.TestCase):
    def test_exact_snapshot(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(Path, "home", return_value=Path(folder)):
            base = Path(folder) / "Library/Developer/CoreSimulator/Devices/A"
            base.mkdir(parents=True)
            data = dict(UDID="A", runtime="r", deviceType="phone", state=1, name="Test")
            (base / "device.plist").write_bytes(plistlib.dumps(data))
            out = Path(folder) / "list.json"

            def matches(rows):
                out.write_text(json.dumps({"devices": {"r": rows}}))
                return simulator_devices(out, {}, Path(folder))

            item = dict(udid="A", deviceTypeIdentifier="phone", name="Test", state="Shutdown")
            self.assertTrue(matches([item]))
            self.assertFalse(matches([]))
            self.assertFalse(matches([item, item]))
            for key, value in (("udid", "B"), ("deviceTypeIdentifier", "tablet"),
                               ("name", "Other"), ("state", "Booted")):
                self.assertFalse(matches([{**item, key: value}]))
