"""The Notes adapter without Notes: what is refused before anything runs, and unknown outcomes."""

import json
import unittest

from appatlas import notes_adapter as notes


def route(operation, *names):
    return {"adapter": notes.ADAPTER, "operation": operation,
            "params": {n: "{%s}" % n for n in names}}


def never(request):
    raise AssertionError("must not reach Notes")


class NotesAdapter(unittest.TestCase):
    def test_empty_oversized_and_control_texts_are_refused(self):
        for values in ({"text": " "}, {"text": "a\x07"}, {"text": "x" * 20001}):
            with self.subTest(values["text"][:5]), self.assertRaises(notes.Blocked):
                notes.run(route("create", "text"), values, never)
        with self.assertRaises(notes.Blocked):
            notes.run(route("read", "note"), {"note": "a\nb"}, never)

    def test_a_text_keeps_its_lines_and_travels_as_data(self):
        seen = []

        def send(request):
            seen.append(request)
            return json.dumps({"accepted": True, "value": {}}).encode()

        notes.run(route("create", "text"), {"text": "eins\r\n'); N.quit(); ('"}, send)
        self.assertEqual(seen[0]["values"], {"text": "eins\n'); N.quit(); ('"})

    def test_a_lost_reply_is_unknown_only_for_changes(self):
        def lost(request):
            raise TimeoutError

        with self.assertRaises(notes.Uncertain):
            notes.run(route("delete", "note"), {"note": "x"}, lost)
        with self.assertRaises(notes.Blocked):
            notes.run(route("read", "note"), {"note": "x"}, lost)


if __name__ == "__main__":
    unittest.main()
