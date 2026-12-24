import json
import unittest
from pathlib import Path

CONTRACT = Path(__file__).resolve().parents[1] / "docs/contracts/logic-control-routes-v1.json"
FORBIDDEN = set(range(8)) | set(range(91, 96))


class LogicRouteContract(unittest.TestCase):
    def test_routes_are_complete_and_never_reach_record_or_transport(self):
        doc = json.loads(CONTRACT.read_text(encoding="utf-8"))
        self.assertEqual(doc["format"], "kb-logicroutes/1")
        ids = [route["id"] for route in doc["routes"]]
        self.assertEqual(len(ids), len(set(ids)))
        for route in doc["routes"]:
            self.assertIn(route["via"], {"file", "mcu", "ax_menu", "ax_element"}, route["id"])
            self.assertIn(route["evidence"], doc["evidence_levels"], route["id"])
            note = route.get("mcu", {}).get("note")
            if isinstance(note, int):
                self.assertNotIn(note, FORBIDDEN, route["id"])
