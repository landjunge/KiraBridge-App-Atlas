import json
import unittest
from pathlib import Path

from appatlas import schema


class ParagraphFilter(unittest.TestCase):
    def test_no_workflow_or_external_action(self):
        path = Path(__file__).resolve().parents[1] / "cards/macos/automator/card.json"
        for index in range(3):
            card = json.loads(path.read_bytes())
            schema.validate(card)
            card["actions"][index]["routes"][0]["args"][0] = "workflow"
            with self.assertRaises(schema.CardError):
                schema.validate(card)
