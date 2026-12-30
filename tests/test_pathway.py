"""The five steps with stand-ins for the app, and the rule for cards in dist/."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from appatlas import package, pathway

ROOT = Path(__file__).resolve().parents[1]
ITEMS = [package.read(p) for p in sorted((ROOT / "dist" / "macos").glob("*.kbcard"))]
NOTES = next(i["card"] for i in ITEMS if i["card"]["app"]["id"] == "com.apple.Notes")


def known(**classes):
    return {"classes": {k: {"properties": {p: {"type": "text", "writable": True} for p in v}}
                        for k, v in classes.items()}, "commands": {}}


def properties(words, cls):
    return words["classes"].get(cls, {}).get("properties", {})


@mock.patch.object(pathway.jxa, "properties", properties)  # CI has no adapter library
class StepTests(unittest.TestCase):
    def test_app_by_german_or_english_name_and_bundle_id(self):
        for query in ("Notizen", "Notes", "com.apple.Notes"):
            self.assertEqual(pathway.find_app(ITEMS, query)[0]["card"]["app"]["id"],
                             "com.apple.Notes")
        with self.assertRaises(pathway.Stop) as stop:
            pathway.find_app(ITEMS, "Gibt es nicht")
        self.assertEqual(stop.exception.step, 1)

    def test_print_center_names(self):
        for name in ("Print Center", "Druckzentrum", "Druckzentrale", "com.apple.printcenter"):
            cards = pathway.find_app(ITEMS, name)
            self.assertEqual(len(cards), 1)
            for action in cards[0]["card"]["actions"]:
                for language in ("de", "en"):
                    phrase = action["intents"][language][0]
                    self.assertEqual(pathway.find_action(cards, phrase)[1]["id"], action["id"])

    def test_catalogue_titles_resolve_in_both_languages(self):
        items = pathway.find_app(ITEMS, "System Events")
        index, = (ROOT / "dist/macos/search").glob("macos.com.apple.systemevents-*.json")
        entries = json.loads(index.read_text(encoding="utf-8"))["actions"]
        texts = {a["id"]: pathway.search.texts(items[0]["card"], a, a["routes"][0])
                 for a in items[0]["card"]["actions"]}
        with mock.patch.object(pathway.search, "texts", lambda c, a, r: texts[a["id"]]):
            for entry in entries:
                for title in entry["title"].values():
                    self.assertEqual(pathway.find_action(items, title)[1]["id"], entry["id"])
            with self.assertRaises(pathway.Stop):
                pathway.find_action(items, "Datei: Name lesen · Andere App")

    def test_system_events_create_item_checks_the_key_and_value(self):
        card = next(i["card"] for i in ITEMS if i["card"]["app"]["id"] == "com.apple.systemevents")
        action = next(a for a in card["actions"] if a["id"] == "script.make.property-list-item")
        values = {"container": "/tmp/test.plist", "name": "Ä & B", "value": "new"}
        for accepted, got, ok in [(True, "new", True), (True, "old", False), (False, "new", False)]:
            read = mock.Mock(return_value={"accepted": accepted, "value": got})
            self.assertEqual(pathway.verify(card, action, action["routes"][0], values, {}, read),
                             ("readback", ok))
            read.assert_called_once()
            reader, _, params = read.call_args.args
            self.assertEqual(reader["id"], "get.property-list-item.value")
            self.assertEqual(params, {"object": values["container"], "item": values["name"]})

    def test_wireless_diagnostics_names(self):
        for name in ("Wireless Diagnostics", "Diagnose für drahtlose Umgebungen", "com.apple.wifi.diagnostics"):
            cards = pathway.find_app(ITEMS, name)
            self.assertEqual(len(cards), 1)
            for action in cards[0]["card"]["actions"]:
                for language in ("de", "en"):
                    phrase = action["intents"][language][0]
                    self.assertEqual(pathway.find_action(cards, phrase)[1]["id"], action["id"])

    def test_directory_utility_names(self):
        for name in ("Directory Utility", "Verzeichnisdienste", "com.apple.DirectoryUtility"):
            cards = pathway.find_app(ITEMS, name)
            self.assertEqual(len(cards), 1)
            for action in cards[0]["card"]["actions"]:
                for language in ("de", "en"):
                    phrase = action["intents"][language][0]
                    self.assertEqual(pathway.find_action(cards, phrase)[1]["id"], action["id"])

    def test_certificate_assistant_names(self):
        for name in ("Certificate Assistant", "Zertifikatsassistent", "com.apple.CertificateAssistant"):
            cards = pathway.find_app(ITEMS, name)
            self.assertEqual(len(cards), 1)
            for action in cards[0]["card"]["actions"]:
                for language in ("de", "en"):
                    phrase = action["intents"][language][0]
                    self.assertEqual(pathway.find_action(cards, phrase)[1]["id"], action["id"])

    def test_installer_names(self):
        for name in ("Installer", "Installationsprogramm", "com.apple.installer"):
            cards = pathway.find_app(ITEMS, name)
            self.assertEqual(len(cards), 1)
            for action in cards[0]["card"]["actions"]:
                for language in ("de", "en"):
                    phrase = action["intents"][language][0]
                    self.assertEqual(pathway.find_action(cards, phrase)[1]["id"], action["id"])

    def test_activity_monitor_names(self):
        for name in ("Activity Monitor", "Aktivitätsanzeige", "com.apple.ActivityMonitor"):
            cards = pathway.find_app(ITEMS, name)
            self.assertEqual(len(cards), 1)
            for action in cards[0]["card"]["actions"]:
                for language in ("de", "en"):
                    phrase = action["intents"][language][0]
                    self.assertEqual(pathway.find_action(cards, phrase)[1]["id"], action["id"])

    def test_system_information_names(self):
        for name in ("System Information", "Systeminformationen", "com.apple.SystemProfiler"):
            cards = pathway.find_app(ITEMS, name)
            self.assertEqual(len(cards), 1)
            for action in cards[0]["card"]["actions"]:
                for language in ("de", "en"):
                    phrase = action["intents"][language][0]
                    self.assertEqual(pathway.find_action(cards, phrase)[1]["id"], action["id"])

    def test_audio_midi_setup_names(self):
        for query in ("Audio-MIDI-Setup", "Audio MIDI Setup", "com.apple.audio.AudioMIDISetup"):
            cards = pathway.find_app(ITEMS, query)
            self.assertEqual(len(cards), 1)
            self.assertEqual(pathway.find_action(cards, "Soundkarten auflisten")[1]["id"],
                             "audio-devices")

    def test_duplicate_declared_intents_stay_ambiguous(self):
        cards = pathway.find_app(ITEMS, "Audio MIDI Setup")
        with self.assertRaises(pathway.Stop) as stop:
            pathway.find_action(cards + cards, "Soundkarten auflisten")
        self.assertEqual(stop.exception.blocker, "mehrdeutig")

    def test_a_name_with_an_addition_is_also_found_without_it(self):
        for query in ("Logic Pro", "Logic Pro (offenes Projekt)", "com.apple.logic10"):
            self.assertEqual(pathway.find_app(ITEMS, query)[0]["card"]["app"]["id"],
                             "com.apple.logic10")

    def test_unclear_intent_lists_the_candidates(self):
        with self.assertRaises(pathway.Stop) as stop:
            # The card by name (macos.com.apple.notes.text) has one plain "read"; the
            # dictionary card alone has many.
            cards = [i for i in pathway.find_app(ITEMS, "Notizen")
                     if i["card"]["id"] == "macos.com.apple.notes"]
            pathway.find_action(cards, "lesen")
        self.assertEqual(stop.exception.step, 2)

    def test_target_from_default_name_or_id(self):
        route = {"kind": "apple_event", "command": "make", "class": "note"}
        asked = []

        def call(operation, params):
            asked.append(params)
            if params.get("property") == "default account":
                return {"ok": True, "value": "A"}
            if params.get("property") == "default folder":
                return {"ok": True, "value": "F-default"}
            step = params["object"][0]
            return {"ok": step.get("name") == "Atlas", "value": "F-atlas"}

        words = known(application=["default account"], account=["default folder"])
        resolve = pathway.resolve
        self.assertEqual(resolve("com.apple.Notes", route, "container", None, call, words),
                         "F-default")
        self.assertEqual(resolve("com.apple.Notes", route, "container", "Atlas", call, words),
                         "F-atlas")
        with self.assertRaises(pathway.Stop):
            resolve("com.apple.Notes", route, "container", "fehlt", call, words)

    def test_numeric_app_ids_cross_the_card_boundary_as_text(self):
        from appatlas.apps import music, mail
        for app, cls, module in (("Music", "EQ preset", music), ("TV", "user playlist", music),
                                 ("mail", "outgoing message", mail)):
            route = {"kind": "apple_event", "class": cls, "command": "exists"}
            for given in ("4437", "Atlas"):
                def read(operation, params):
                    key = "name" if given == "Atlas" else "id"
                    return {"ok": key in params["object"][0], "value": 4437}

                value = pathway.resolve("com.apple." + app, route, "object", given, read, {})
                self.assertEqual(value, "4437")
                _, params = module.translate(route, {"object": value})
                self.assertEqual(params["object"][0]["id"], 4437)

    def test_several_objects_without_default_are_reported_not_guessed(self):
        def call(operation, params):
            return {"ok": True, "value": ["a", "b"]}

        with self.assertRaises(pathway.Stop) as stop:
            pathway.default("calendar", call, known(application=[]), "container")
        self.assertEqual((stop.exception.blocker, stop.exception.choices), ("mehrdeutig", ["a", "b"]))


class RunTests(unittest.TestCase):
    def walk(self, intent, given, answers):
        sent = []

        def runner(card, route, values):
            sent.append((route["command"], values))
            return {"accepted": True, "value": answers.pop(0)}

        def choose(card, action, receipts, host):
            return action["routes"][0], "tested_once"

        def proven(card, action, receipts, host):
            return {route["id"]: {} for route in action["routes"]}

        with mock.patch.object(pathway, "choose", choose), \
                mock.patch.object(pathway, "proven", proven):
            done = pathway.run(ITEMS, {}, "Notizen", intent, given, runner,
                               lambda app: None, lambda app: {})
        return done, sent

    def test_write_is_confirmed_by_a_separate_read(self):
        action = next(a["id"] for a in NOTES["actions"] if a["routes"][0].get("command") == "set"
                      and a["routes"][0].get("property") == "name"
                      and a["routes"][0]["class"] == "note")
        given = {"object": "kbref:x", "value": "Neu"}
        done, sent = self.walk(action, given, [None, "Neu"])
        self.assertEqual((done["ok"], done["verified"]), (True, "readback"))
        self.assertEqual([c for c, _ in sent], ["set", "get"])
        done, sent = self.walk(action, given, [None, "Alt"])
        self.assertEqual((done["ok"], done["step"]), (False, 5))
        self.assertEqual(sum(c == "set" for c, _ in sent), 1)  # never repeated


    def test_a_change_never_picks_its_own_object(self):
        action = next(a["id"] for a in NOTES["actions"]
                      if a["routes"][0].get("command") == "delete"
                      and a["routes"][0]["class"] == "note")
        done, sent = self.walk(action, {}, [])
        self.assertEqual((done["ok"], done["step"], sent), (False, 3, []))


class ConfirmationTests(unittest.TestCase):
    """What counts as proof that a change happened."""

    def test_an_old_output_file_is_no_proof(self):
        action = {"effect": "write", "params": {"out": {"type": "output_file"}}}
        with tempfile.TemporaryDirectory() as folder:
            values = {"out": str(Path(folder, "a.txt"))}

            def check(before):
                return pathway.verify({}, action, {}, values, {}, None, before)

            missing = pathway.stamps(action, values)
            self.assertEqual(check(missing), ("output_file", False))
            Path(values["out"]).write_text("alt")
            self.assertEqual(check(missing), ("output_file", True))
            old = pathway.stamps(action, values)
            self.assertEqual(check(old), ("output_file", False))  # nothing was written
            self.assertEqual(check(None), ("output_file", False))
            Path(values["out"]).write_text("neuer Inhalt")
            self.assertEqual(check(old), ("output_file", True))

    def test_contacts_creation_uses_only_the_matching_owner_and_detail(self):
        card = next(i["card"] for i in ITEMS if i["card"]["app"]["id"] == "com.apple.AddressBook")
        for action in card["actions"]:
            if not action["id"].startswith("script.make."):
                continue
            route = action["routes"][0]
            cls = route["class"]
            nested = cls not in ("person", "group")
            parent = [{"class": "person", "id": "P"}] if nested else []
            expected = {"object": "P", "item": "N"} if nested else {"object": "N"}
            leaf = {"class": cls, "id": "N"}

            def check(ref):
                return pathway.verify(card, action, route, {"container": "P"},
                                      {"value": ref}, execute)

            execute = mock.Mock(return_value={"accepted": True, "value": True})
            for ref in ("N", "kbref:" + json.dumps(parent + [leaf])):
                self.assertEqual(check(ref), ("exists", True))
                self.assertEqual(execute.call_args.args[2], expected)
            execute.reset_mock()
            for bad in ("kbref:broken", "kbref:[]",
                        "kbref:" + json.dumps([{"class": "person", "id": "X"}, leaf]),
                        "kbref:" + json.dumps(parent + [{"class": "unknown", "id": "N"}])):
                self.assertEqual(check(bad), ("exists", False))
            execute.assert_not_called()

    def test_a_new_object_needs_an_actual_answer(self):
        make = {"kind": "apple_event", "command": "make", "class": "note"}
        for command, rejected, accepted in (("exists", (None, False, "false"), True),
                                            ("get", (None,), False)):
            read = {"id": "r", "effect": "read", "params": {"object": {}},
                    "routes": [{"id": "j", "kind": "apple_event", "command": command,
                                "class": "note"}]}
            card = {"actions": [read]}

            def check(value, subject="N1"):
                return pathway.verify(card, {"effect": "write", "params": {}}, make, {},
                                      {"value": subject},
                                      lambda *_: {"accepted": True, "value": value})[1]

            for value in rejected:
                self.assertFalse(check(value), (command, value))
            self.assertTrue(check(accepted), command)
            self.assertFalse(check(accepted, subject=None))

    def test_the_route_that_ran_decides_how_the_target_is_checked(self):
        def read(name, cls):
            return {"id": name, "effect": "read", "params": {"object": {}},
                    "routes": [{"id": cls, "kind": "apple_event", "command": "exists",
                                "class": cls}]}

        card = {"actions": [read("a", "note"), read("b", "folder")]}
        first = {"kind": "apple_event", "command": "make", "class": "note"}
        second = {"kind": "apple_event", "command": "make", "class": "folder"}
        self.assertEqual(pathway.companion(card, first)[0]["id"], "a")
        self.assertEqual(pathway.companion(card, second)[0]["id"], "b")
        action = {"effect": "write", "params": {"container": {"type": "app_object"}},
                  "routes": [{"kind": "cli"}, first]}
        self.assertTrue(pathway.may_omit(action, "container", first))
        self.assertFalse(pathway.may_omit(action, "container", action["routes"][0]))


class CardRuleTests(unittest.TestCase):
    def test_no_card_in_dist_gains_an_unrecorded_gap(self):
        """A new or changed card either completes the path or its gap is written down."""
        recorded = json.loads((ROOT / "evidence" / "path-gaps.json").read_text(encoding="utf-8"))
        for item in ITEMS:
            card = item["card"]
            for step, actions in pathway.audit(card, item["receipts"]).items():
                allowed = set(recorded.get(card["id"], {}).get(str(step), []))
                self.assertEqual(sorted(set(actions) - allowed), [], f"{card['id']} step {step}")


if __name__ == "__main__":
    unittest.main()


class ShortcutFolderTests(unittest.TestCase):
    def check(self, aid, values, reply, answers):
        card = next(i["card"] for i in ITEMS if i["card"]["app"]["id"] == "com.apple.shortcuts")
        action = next(a for a in card["actions"] if a["id"] == aid)
        seen = []

        def observe(reader, route, params):
            self.assertEqual("script.exists.folder", reader["id"])
            seen.append(params["object"])
            value = answers[0 if params["object"] != "B" else 1]
            return {"accepted": value is not None, "value": value}

        method, ok = pathway.verify(card, action, action["routes"][0], values,
                                    {"value": reply}, observe)
        return ok, list(dict.fromkeys(seen))

    def test_creation_checks_name_and_independent_existence(self):
        name = 'Ähre "B"'
        for app in ("Kurzbefehle", "Shortcuts"):
            ref = f'Application("{app}").folders.byName({json.dumps(name)})'
            reply = {"stable": False, "reference": ref}
            for value in (False, None, True):
                self.assertEqual(self.check("make.folder", {"name": name}, reply, [value]),
                                 (value is True, [name]))
            for wrong in (ref + ".delete()", ref.replace("folders", "shortcuts"),
                          ref.replace("B", "C"), ref.replace(app, "Other")):
                result = self.check("make.folder", {"name": name},
                                    {"stable": False, "reference": wrong}, [])
                self.assertEqual(result, (False, []))

    def test_rename_checks_both_keys(self):
        for old, new in [(True, True), (False, False), (None, True), (False, None), (False, True)]:
            ok, seen = self.check("set.folder.name", {"object": "A", "value": "B"}, None,
                                  [old, new])
            self.assertEqual(ok, old is False and new is True)
            self.assertEqual(seen, ["A", "B"] if old is False else ["A"])


class ReminderDayTests(unittest.TestCase):
    def test_only_all_day_checks_local_midnight(self):
        from datetime import datetime, timedelta, timezone

        card = next(i["card"] for i in ITEMS if i["card"]["app"]["id"] == "com.apple.reminders")
        day = datetime(2026, 6, 7).astimezone()
        midnight = day.astimezone(timezone.utc)
        wanted = (day + timedelta(hours=10)).isoformat()
        for value, matches in [(midnight.isoformat(), True), (day.isoformat(), True),
                               ((midnight + timedelta(days=1)).isoformat(), False),
                               ((midnight - timedelta(days=1)).isoformat(), False),
                               ((midnight + timedelta(seconds=1)).isoformat(), False),
                               (None, False), ("2026-06-07", False), ("bad", False)]:
            for prop in ("allday-due-date", "due-date"):
                action = next(a for a in card["actions"] if a["id"] == "set.reminder." + prop)
                read = mock.Mock(return_value={"accepted": True, "value": value})
                params = {"object": "Test", "value": wanted}
                result = pathway.verify(card, action, action["routes"][0], params, {}, read)
                self.assertEqual(result, ("readback", matches and prop == "allday-due-date"))


class MailSignatureTests(unittest.TestCase):
    def test_only_mail_signature_content_allows_one_added_space(self):
        mail = next(i["card"] for i in ITEMS if i["card"]["app"]["id"] == "com.apple.mail")
        action = next(a for a in mail["actions"] if a["id"] == "set.signature.content")
        for text, accepted, matches in [("A", True, True), ("A ", True, True),
                                        ("A  ", True, False), (" A", True, False),
                                        ("B ", True, False), ("A ", False, False),
                                        (None, True, False), ("A\n", True, False)]:
            read = mock.Mock(return_value={"accepted": accepted, "value": text})
            args = (action, action["routes"][0], {"object": "Test", "value": "A"}, {}, read)
            self.assertEqual(pathway.verify(mail, *args), ("readback", matches))
            self.assertEqual(read.call_args.args[2], {"object": "Test"})
            if text == "A " and accepted:
                other = dict(mail, app={"id": "test.other"})
                self.assertEqual(pathway.verify(other, *args), ("readback", False))


class NoteHeadingTests(unittest.TestCase):
    def test_only_exact_notes_heading_rendering_matches(self):
        action = next(a for a in NOTES["actions"] if a["id"] == "set.note.body")
        raw = "<div><h1>Küste &amp; Meer</h1></div>"
        html = '<div><b><span style="font-size: 24px">Küste &amp; Meer</span></b></div>'
        for got, match in [(html.replace("&amp; ", "&amp "), True),
                           (html.replace("&amp; ", "&amp"), False), (html, True), (html + "\n", True), (raw, True), (None, False),
                           (html + "<div>Extra</div>", False), (html + "\n\n", False),
                           (raw + "\n\n", False),
                           (html.replace("Meer", "See"), False), (html.replace("24", "18"), False)]:
            read = mock.Mock(return_value={"accepted": True, "value": got})
            args = (action, action["routes"][0], {"object": "Test", "value": raw}, {}, read)
            self.assertEqual(pathway.verify(NOTES, *args), ("readback", match))
            if got == html:
                self.assertEqual(pathway.verify(dict(NOTES, app={"id": "test"}), *args),
                                 ("readback", False))
                args[2]["value"] = raw.replace("Meer", "<i>Meer</i>")
                read.return_value["value"] = html.replace("Meer", "<i>Meer</i>")
                self.assertEqual(pathway.verify(NOTES, *args), ("readback", False))
