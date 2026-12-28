import json
import unittest
from pathlib import Path

from appatlas import schema


class Boop(unittest.TestCase):
    def test_only_text_tools(self):
        path = Path(__file__).resolve().parents[1] / "cards/macos/boop/card.json"
        card = json.loads(path.read_bytes())
        schema.validate(card)
        card["actions"][0]["routes"][0]["args"][0] = "EvalJavascript"
        with self.assertRaises(schema.CardError):
            schema.validate(card)
