"""The five steps with stand-ins for the app, and the rule for cards in dist/."""

import json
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

    def test_unclear_intent_lists_the_candidates(self):
        with self.assertRaises(pathway.Stop) as stop:
            pathway.find_action(pathway.find_app(ITEMS, "Notizen"), "lesen")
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

        with mock.patch.object(pathway, "choose", choose):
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
