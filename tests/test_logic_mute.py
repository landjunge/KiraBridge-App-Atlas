"""Exercise the pending driver with synthetic AX elements, never an open project."""

import unittest
from unittest.mock import patch

from appatlas import logic_adapter
from appatlas import logic_live as live
from appatlas import logic_write as writer
from prototypes import logic_mute as candidate


def element(title, *children, **attrs):
    return {"AXTitle": title, "AXChildren": list(children), **attrs}


class MuteReadback(unittest.TestCase):
    def setUp(self):
        self.button = element("Ton aus", AXEnabled=True, AXValue="aus")
        self.strips = [element(name, AXRole="AXLayoutItem") for name in "ABC"]
        self.strips[0]["AXChildren"] = [self.button]
        self.headers = [element(f"Spur {n} „{name}“", element("Mute", AXValue=0))
                        for n, name in enumerate("ABC", 1)]
        self.mixer = element("Mixer", *self.strips, AXRole="AXLayoutArea")
        self.window = element("Demo - Spuren", self.mixer, element("Spuren Titel", *self.headers),
                              AXSubrole="AXStandardWindow")
        self.app = element("Logic", AXWindows=[self.window])
        self.mute = self.headers[0]["AXChildren"][0]
        self.start = self.enterContext(patch.object(writer, "_prepare"))
        self.press = self.enterContext(patch.object(writer, "_press"))
        self.enterContext(patch.object(candidate.time, "sleep"))
        self.enterContext(patch.object(live, "logic", return_value=self.app))
        for module in (live, candidate.tracks):
            self.enterContext(patch.object(module, "attr", side_effect=lambda e, k: e.get(k)))

    def apply(self, value=1):
        return candidate.set_mute("Demo", 1, "A", value, apply=True)

    def test_stale_mixer(self):
        self.press.side_effect = lambda _: self.mute.update(AXValue=1)
        result = self.apply()
        self.assertTrue(result["reached"])
        self.assertFalse(result["before"])
        self.assertTrue(result["after"])
        self.press.assert_called_once_with(self.button)
        self.assertEqual(self.button["AXValue"], "aus")
        self.assertTrue(self.apply()["reached"])
        self.press.assert_called_once()

    def test_unchanged_header_after_press_is_not_success_or_retried(self):
        self.press.return_value = True
        self.assertFalse(self.apply()["reached"])
        self.press.assert_called_once_with(self.button)

    def test_preview_and_unmute(self):
        self.mute.update(AXValue="ein")
        preview = candidate.set_mute("Demo", 1, "A", 0)
        self.assertTrue(preview["before"])
        self.assertFalse(preview["applied"])
        self.assertNotIn("reached", preview)
        self.press.assert_not_called()
        self.press.side_effect = lambda _: self.mute.update(AXValue="off")
        self.assertTrue(self.apply(0)["reached"])
        self.press.assert_called_once()

    def test_ambiguous_or_unknown(self):
        for value in (None, "unknown", "mixed", 2, -1):
            with self.subTest(value=value):
                self.mute.update(AXValue=value)
                with self.assertRaisesRegex(live.LogicError, "mute_header_unconfirmed"):
                    self.apply()
        self.mute.update(AXValue=0)
        self.strips[-1].update(AXTitle="A")
        with self.assertRaisesRegex(live.LogicError, "mute_header_unconfirmed"):
            self.apply()
        self.press.assert_not_called()

    def test_wrong_name_number_or_duplicate_header(self):
        for title in ("Spur 2 „A“", "Spur 1 „B“", "Spur 1 „A“"):
            with self.subTest(title=title):
                self.headers[1]["AXTitle"] = title
                with self.assertRaisesRegex(live.LogicError, "mute_header_unconfirmed"):
                    self.apply()
        self.press.assert_not_called()

    def test_wrong_target_invalid_value_or_unsafe_button(self):
        for args in (("", 1, "A", 1), ("Demo", 1, "A", 2), ("Demo", True, "A", 1)):
            with self.assertRaises(writer.NothingWritten):
                candidate.set_mute(*args, apply=True)
        self.start.assert_not_called()
        for args in (("other", 1, "A", 1), ("Demo", 2, "A", 1), ("Demo", 5, "A", 1)):
            with self.assertRaises(live.LogicError):
                candidate.set_mute(*args, apply=True)
        self.button["AXEnabled"] = False
        with self.assertRaisesRegex(live.LogicError, "mute_button_unconfirmed"):
            self.apply()
        self.button["AXEnabled"] = True
        self.strips[0]["AXChildren"].append(self.button)
        with self.assertRaisesRegex(live.LogicError, "mute_button_unconfirmed"):
            self.apply()
        self.press.assert_not_called()

    def test_dialog_or_duplicate_mixer_stops_before_press(self):
        self.app["AXWindows"].append(element("Dialog"))
        with self.assertRaisesRegex(live.LogicError, "mute_project_unconfirmed"):
            self.apply()
        self.app["AXWindows"].pop()
        self.window["AXChildren"].append(self.mixer)
        with self.assertRaisesRegex(live.LogicError, "mute_mixer_unconfirmed"):
            self.apply()
        self.press.assert_not_called()

    def test_changed_strip_after_press_is_uncertain(self):
        self.press.side_effect = lambda _: self.strips[0].update(AXTitle="Changed")
        with self.assertRaises(logic_adapter.Uncertain):
            self.apply()
        self.press.assert_called_once_with(self.button)

    def test_dialog_after_press_is_uncertain(self):
        self.press.side_effect = lambda _: self.app["AXWindows"].append(element("Dialog"))
        with self.assertRaises(logic_adapter.Uncertain):
            self.apply()
        self.press.assert_called_once_with(self.button)

    def test_project_change_after_press_is_uncertain(self):
        self.press.side_effect = lambda _: self.window.update(AXTitle="Other - Spuren")
        with self.assertRaises(logic_adapter.Uncertain):
            self.apply()
        self.press.assert_called_once_with(self.button)

    def test_error_during_press_is_uncertain(self):
        self.press.side_effect = OSError("no reply")
        with self.assertRaises(logic_adapter.Uncertain):
            self.apply()
        self.press.assert_called_once_with(self.button)

    def test_read_cannot_confirm_mute_when_a_dialog_is_present(self):
        self.app["AXWindows"].append(element("Dialog"))
        self.assertIsNone(candidate.mixer("Demo")["strips"][0]["mute"])
        self.press.assert_not_called()

    def test_mixer_uses_only_confirmed_header_preserving_other_controls(self):
        self.mute.update(AXValue="on")
        self.strips[0]["AXChildren"].append(element("Solo", AXValue="aus"))
        self.assertFalse(live.mixer("Demo")["strips"][0]["mute"])
        strip = candidate.mixer("Demo")["strips"][0]
        self.assertTrue(strip["mute"])
        self.assertFalse(strip["solo"])
        self.window["AXChildren"].pop()
        self.assertIsNone(candidate.mixer("Demo")["strips"][0]["mute"])
        self.press.assert_not_called()
