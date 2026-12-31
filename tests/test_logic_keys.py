import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

from appatlas import logic_adapter, logic_key_names as names, logic_keys as keys
from appatlas.logic_write import NothingWritten

_spec = importlib.util.spec_from_file_location(
    "logic_keys_assign", Path(__file__).parents[1] / "scripts/logic_keys_assign.py")
assign = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(assign)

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
                patch.object(keys.live, "logic"), \
                patch.object(keys.live, "project_window", return_value=("p", None)), \
                patch.object(keys, "_send") as send:
            values = {"project": "p", "area": keys.GLOBAL, "command": "Marker löschen *"}
            self.assertEqual(keys.run(route("run_command"), values)["error"],
                             "use_run_risky_command")
            values["command"] = "Cycle-Modus ein/aus"
            self.assertEqual(keys.run(route("run_risky_command"), values)["error"],
                             "not_a_risky_command")
            send.assert_not_called()

    STORED = {
        760: {"Key": 107, "Modifier": 8, "CharCode": 107, "Flags": 0},
        1329: {"Key": 183, "Modifier": 1, "CharCode": 0, "Flags": 1},
        1330: {"Key": 114, "Modifier": 40, "CharCode": 114, "Flags": 0},
    }

    def test_stored_entries_become_keys(self):
        def entry(key, marks=0, char=0, flags=0):
            return {"Key": key, "Modifier": marks, "CharCode": char, "Flags": flags}

        for stored, key, shown in (
                (entry(114, 40, 114), (15, 0x180000), "⌥⌘R"),
                (entry(0, 1, 0xF701), (125, 0xA20000), "⇧↓"),
                (entry(82, 4, 0, 1), (82, 0x240000), "⌃[82]"),
                (entry(200, 9, 0, 1), (200, 0xA0000), "program key")):
            self.assertEqual(keys._key(stored, LAYOUT), key)
            self.assertEqual(keys._shown(stored), shown)

    def test_names_are_complete_and_unambiguous(self):
        with patch.object(keys, "_build", return_value=names.BUILD), \
                patch.object(keys, "_stored", return_value=self.STORED), \
                patch.object(keys, "_layout", return_value=LAYOUT), \
                patch.object(keys, "parse", return_value=(1, 0)):
            rows = keys.catalogue()
        self.assertEqual(len(rows), 2173)
        self.assertEqual(len({(r["area"], r["command"]) for r in rows}), len(rows))
        found = {r["number"]: r for r in rows}
        self.assertEqual(found[1329]["send"], (183, 0x20000))
        self.assertEqual(found[1]["blocked_by"], "no_key_assigned")
        with patch.object(keys, "_build", return_value="1"), \
                self.assertRaisesRegex(NothingWritten, "unknown_for_this_logic"):
            keys.catalogue()

    def test_every_missing_key_gets_its_own_code(self):
        own = {"Key": 183, "Modifier": 1, "CharCode": 0, "Flags": 1}
        stored = {str(n): own for n in sorted(names.COMMANDS)[:700]}  # Logic brings over 700
        new = assign.missing(stored)
        self.assertEqual(len(new) + len(stored), len(names.COMMANDS))
        self.assertFalse(set(new) & set(stored))
        codes = [(e["Key"], e["Modifier"]) for e in new.values()]
        self.assertEqual(len(set(codes)), len(codes))
        self.assertNotIn((183, 1), codes)
        self.assertTrue(all(key >= keys.PROGRAM and marks for key, marks in codes))

    def drive(self, others=(), after=None, windows=(), key=200, area=keys.GLOBAL, active="Spuren"):
        row = {"number": 1, "area": area, "command": "Cycle-Modus ein/aus", "key": "x",
               "send": (key, 0), "blocked_by": None}
        rows = [row, *({**row, "number": n, "area": a, "command": c}
                       for n, (a, c) in enumerate(others, 2))]
        states = [{"cycle": False}] + [after or {"cycle": False}] * 90
        shown = [{"AXSubrole": "AXStandardWindow"}, *windows]
        with patch.object(keys, "_prepare"), patch.object(keys, "catalogue", return_value=rows), \
                patch.object(keys.live, "logic"), \
                patch.object(keys.live, "project_window", return_value=("p", None)), \
                patch.object(keys, "attr", side_effect=lambda element, name:
                             shown if name == "AXWindows" else element.get(name)), \
                patch.object(keys.logic_tracks, "_in_front") as front, \
                patch.object(keys, "WAIT", 0.02), \
                patch.object(keys, "_active", return_value=keys.ACTIVE[active]), \
                patch.object(keys, "_focus", return_value=None), \
                patch.object(keys, "snapshot", side_effect=states), \
                patch.object(keys, "_send") as send:
            reply = keys.run(route("run_command"), {"project": "p", "area": area,
                                                    "command": row["command"]})
        self.fronted = front.call_count
        return reply, send.call_count

    def test_only_a_visible_change_counts(self):
        reply, sent = self.drive(after={"cycle": True})
        self.assertTrue(reply["accepted"])
        self.assertEqual(reply["value"]["changed"], {"cycle": {"before": False, "after": True}})
        self.assertEqual((sent, self.fronted), (1, 0))
        reply, sent = self.drive()
        self.assertEqual((reply["error"], sent), ("sent_not_confirmed", 1))

    def test_nothing_is_sent_into_doubt(self):
        reply, sent = self.drive(others=[(keys.GLOBAL, "Zurückspulen")])
        self.assertEqual((reply["error"], sent), ("key_also_used_by: Zurückspulen", 0))
        # The same key in an area without the focus does no harm.
        self.assertEqual(self.drive(others=[("Pianorolle", "x")], after={"cycle": True})[1], 1)
        typing = {"AXSubrole": "AXDialog", "AXTitle": "Musiktastatur"}
        reply, sent = self.drive(windows=[typing], key=15)
        self.assertEqual((reply["error"], sent), ("another_window_is_open", 0))
        self.assertEqual(self.drive(windows=[typing], after={"cycle": True})[1], 1)
        for notice in ({**typing, "AXModal": True}, {**typing, "AXTitle": ""}):
            self.assertEqual(self.drive(windows=[notice])[1], 0)

    def test_an_area_needs_its_open_editor_and_logic_in_front(self):
        reply, sent = self.drive(area="Mixer")
        self.assertEqual((reply["error"], sent, self.fronted),
                         ("area_not_active: run Mixer ein-/ausblenden", 0, 1))
        self.assertEqual(self.drive(area="Mixer", active="Mixer", after={"cycle": True})[1], 1)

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
