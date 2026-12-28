import json
import unittest
from pathlib import Path

from appatlas import schema


class Alcom(unittest.TestCase):
    def test_only_project_report(self):
        path = Path(__file__).resolve().parents[1] / "cards/macos/alcom/card.json"
        card = json.loads(path.read_bytes())
        schema.validate(card)
        route = card["actions"][0]["routes"][0]
        for args in (["update"], ["info", "project"], ["resolve", "--project", "{source}"]):
            route["args"] = args
            with self.assertRaisesRegex(schema.CardError, "only a project report"):
                schema.validate(card)
