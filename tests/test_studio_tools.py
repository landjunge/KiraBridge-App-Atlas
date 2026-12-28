import json
import unittest
from pathlib import Path

from appatlas import schema


class StudioTools(unittest.TestCase):
    def test_require_read_only_modes(self):
        path = Path(__file__).resolve().parents[1] / "cards/macos/android-studio/card.json"
        for index, mode in enumerate(("xf", "custom")):
            card = json.loads(path.read_bytes())
            schema.validate(card)
            card["actions"][index]["routes"][0]["args"][0] = mode
            with self.assertRaisesRegex(schema.CardError, "only a new Android Studio report"):
                schema.validate(card)
