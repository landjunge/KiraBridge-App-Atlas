import json
import unittest
from pathlib import Path

from appatlas import schema


class IdeSearch(unittest.TestCase):
    def test_require_read_only_modes(self):
        path = Path(__file__).resolve().parents[1] / "cards/macos/ide-search/card.json"
        for index, mode in enumerate(("--pre", "--follow")):
            card = json.loads(path.read_bytes())
            schema.validate(card)
            card["actions"][index]["routes"][0]["args"][0] = mode
            with self.assertRaisesRegex(schema.CardError, "not reviewed|only a new IDE search report"):
                schema.validate(card)
