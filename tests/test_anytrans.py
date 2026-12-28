import json
import unittest
from pathlib import Path

from appatlas import schema


class AnyTrans(unittest.TestCase):
    def test_only_local_wav(self):
        path = Path(__file__).resolve().parents[1] / "cards/macos/anytrans/card.json"
        for old, new in (("file", "http"), ("wav", "concat"), ("-n", "-y")):
            card = json.loads(path.read_bytes())
            schema.validate(card)
            args = card["actions"][0]["routes"][0]["args"]
            args[args.index(old)] = new
            with self.assertRaises(schema.CardError):
                schema.validate(card)
