import unittest
from unittest.mock import patch

from appatlas import logic_write as writer


class MuteReadback(unittest.TestCase):
    def exercise(self, values, names=("A", "B", "C")):
        def state(value):
            return {"dialogs": [], "tracks": [
                {"number": index, "name": name, "mute": value}
                for index, name in enumerate(names, 1)]}
        with (patch.object(writer, "_prepare"), patch.object(writer.live, "logic"),
              patch.object(writer.live, "project_window", return_value=("p", "window")),
              patch.object(writer, "walk", return_value=["Mixer"]),
              patch.object(writer, "kids", return_value=list(names)),
              patch.object(writer, "attr", side_effect=lambda e, k:
                           "AXLayoutArea" if e == "Mixer" else "AXLayoutItem"),
              patch.object(writer, "label", side_effect=lambda e: e),
              patch.object(writer.live, "_child", return_value="button"),
              patch.object(writer.live, "switched", return_value=False),
              patch.object(writer.live, "tracks", side_effect=[state(v) for v in values]),
              patch.object(writer.time, "sleep"),
              patch.object(writer, "_press") as press):
            self.press = press
            return writer.strip(1, "A", "mute", 1, True, "p")

    def test_stale_mixer(self):
        self.assertTrue(self.exercise([False, True])["reached"])
        self.press.assert_called_once_with("button")
        self.assertTrue(self.exercise([True, True])["reached"])
        self.press.assert_not_called()
        self.assertFalse(self.exercise([False, False])["reached"])
        self.press.assert_called_once()

    def test_ambiguous_or_unknown(self):
        for names, val in [(("A", "B", "A"), True), (("A", "B", "C"), None)]:
            with self.assertRaisesRegex(writer.LogicError, "mute_header_unconfirmed"):
                self.exercise([val], names)
            self.press.assert_not_called()
