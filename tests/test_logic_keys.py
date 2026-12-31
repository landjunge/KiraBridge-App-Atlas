import unittest
from unittest.mock import patch

from appatlas import logic_adapter, logic_keys as keys
from appatlas.logic_write import NothingWritten

LAYOUT = {"R": 15, "ß": 27, "#": 42, "T": 17, "1": 18}


def route(operation):
    return {"adapter": keys.ADAPTER, "operation": operation,
            "params": {n: "{%s}" % n for n in keys.OPERATIONS[operation][1]}}


class LogicKeysTests(unittest.TestCase):
    def test_shown_keys_become_codes(self):
        self.assertEqual(keys.parse("R", LAYOUT), (15, 0))
        self.assertEqual(keys.parse("⌥⇧ß", LAYOUT), (27, 0xA0000))
        self.assertEqual(keys.parse("⌘1", LAYOUT), (18, 0x100000))
        self.assertEqual(keys.parse("˽", LAYOUT), (49, 0))
        self.assertEqual(keys.parse("↓", LAYOUT), (125, 0xA00000))
        for shown, reason in (("1", "keypad"), ("⌃0", "keypad"), ("⌅", "keypad"),
                              ("Ω", "not_on_this"), ("⌘Ω", "not_on_this")):
            with self.assertRaisesRegex(NothingWritten, reason):
                keys.parse(shown, LAYOUT)

    def test_names_lose_only_the_marks_of_the_list(self):
        self.assertEqual(keys._plain("Projekt sichern unter\xa0…"), "Projekt sichern unter")
        self.assertEqual(keys._plain("Zu Marker Nr. 1 *"), "Zu Marker Nr. 1")
        self.assertEqual(keys._plain("Position … setzen"), "Position … setzen")

    def test_risky_commands_need_their_own_operation(self):
        for name in ("Spur löschen", "Aufnahme", "Widerrufen", "Projekt schließen", "Beenden",
                     "Einsetzen und ersetzen", "Automation aller Spuren auf Aus stellen"):
            self.assertTrue(keys.RISKY.search(name), name)
        for name in ("Cycle-Modus ein/aus", "Nächste Spur auswählen", "Mixer öffnen", "Sichern",
                     "Regionen/Events an Abspielposition teilen"):
            self.assertFalse(keys.RISKY.search(name), name)
        with patch.object(keys, "_prepare"), patch.object(keys, "_layout", return_value=LAYOUT), \
                patch.object(keys.live, "logic"), patch.object(keys.live, "project_window"), \
                patch.object(keys, "_send") as send:
            values = {"project": "p", "area": keys.GLOBAL, "command": "Marker löschen *"}
            self.assertEqual(keys.run(route("run_command"), values)["error"],
                             "use_run_risky_command")
            values["command"] = "Cycle-Modus ein/aus"
            self.assertEqual(keys.run(route("run_risky_command"), values)["error"],
                             "not_a_risky_command")
            send.assert_not_called()

    def test_search_explains_what_stands_in_the_way(self):
        def why(area, key):
            return keys._why_not({"area": area, "command": "x", "key": key}, LAYOUT)

        self.assertIsNone(why(keys.GLOBAL, "R"))
        self.assertEqual(why("Pianorolle", "R"), "area_not_supported")
        self.assertEqual(why(keys.GLOBAL, None), "no_key_assigned")
        self.assertEqual(why(keys.GLOBAL, "1"), "keypad_or_main_key_unclear")

    def drive(self, sharing=(), after=None, windows=()):
        row = {"area": keys.GLOBAL, "command": "Cycle-Modus ein/aus", "key": "R"}

        class Window:
            def __init__(self, app):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def search(self, text):
                return [dict(row)], True

            def sharing(self, key):
                return [(row["area"], row["command"]), *sharing]

        states = [{"cycle": False}] + [after or {"cycle": False}] * 6
        with patch.object(keys, "_prepare"), patch.object(keys, "_layout", return_value=LAYOUT), \
                patch.object(keys.live, "logic"), patch.object(keys.live, "project_window"), \
                patch.object(keys.live, "blocking", return_value=list(windows)), \
                patch.object(keys.logic_tracks, "_in_front"), patch("time.sleep"), \
                patch.object(keys, "_active", return_value=keys.ACTIVE["Spuren"]), \
                patch.object(keys, "_Window", Window), \
                patch.object(keys, "snapshot", side_effect=states), \
                patch.object(keys, "_send") as send:
            reply = keys.run(route("run_command"), {"project": "p", "area": row["area"],
                                                    "command": row["command"]})
        return reply, send.call_count

    def test_only_a_visible_change_counts(self):
        reply, sent = self.drive(after={"cycle": True})
        self.assertTrue(reply["accepted"])
        self.assertEqual(reply["value"]["changed"], {"cycle": {"before": False, "after": True}})
        self.assertEqual(sent, 1)
        reply, sent = self.drive()
        self.assertEqual((reply["accepted"], reply["error"], sent), (False, "sent_not_confirmed", 1))

    def test_nothing_is_sent_into_doubt(self):
        reply, sent = self.drive(sharing=[(keys.GLOBAL, "Zurückspulen")])
        self.assertEqual((reply["error"], sent), ("key_also_used_by: Zurückspulen", 0))
        reply, sent = self.drive(windows=[{"title": "Musiktastatur"}])
        self.assertEqual((reply["error"], sent), ("another_window_is_open", 0))
        # The same key in an area without the focus does no harm.
        self.assertEqual(self.drive(sharing=[("Pianorolle", "x")], after={"cycle": True})[1], 1)

    def test_an_error_after_the_key_is_uncertain(self):
        def broken(*args):
            args[-1]()
            raise keys.LogicError("window gone")

        with patch.object(keys, "run_command", side_effect=broken), \
                self.assertRaises(logic_adapter.Uncertain):
            keys.run(route("run_command"), {"project": "p", "area": "a", "command": "c"})

    def test_changes_stay_short(self):
        before = {"regions": [1, 2], **{f"switch:{n}": True for n in range(20)}}
        found = keys.changes(before, {"regions": [2, 3]})
        self.assertEqual(found, {"regions": {"removed": [1], "added": [3]}, "appeared_or_gone": 20})


if __name__ == "__main__":
    unittest.main()
