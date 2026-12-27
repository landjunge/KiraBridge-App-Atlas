"""Drafts for apps that need the screen: valid, complete, and clearly not proven."""

import json
import unittest
from pathlib import Path

from appatlas import gui, runners, schema

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = sorted((ROOT / "drafts" / "macos").iterdir())


def load(folder):
    return tuple(json.loads((folder / name).read_text(encoding="utf-8"))
                 for name in ("card.json", "cases.json"))


class DraftTests(unittest.TestCase):
    def test_every_function_has_five_different_cases_and_is_marked_unrun(self):
        self.assertEqual(len(DRAFTS), 5)
        for folder in DRAFTS:
            card, plans = load(folder)
            schema.validate(card)
            logs = list(folder.glob("live*.json"))
            self.assertEqual((plans["status"], plans["not_live_tested"]),
                             ("unverified", not logs))
            self.assertEqual(list(plans["actions"]), [a["id"] for a in card["actions"]])
            for action in card["actions"]:
                plan = plans["actions"][action["id"]]
                if not logs:  # no log, no claim
                    self.assertEqual(plan["live_status"], "not_run")
                cases = plan["cases"]
                self.assertEqual(
                    len({json.dumps([c["setup"], c["values"]], sort_keys=True) for c in cases}), 5)
                for case in cases:
                    wanted = {n for n, s in action["params"].items() if s["type"] != "output_file"}
                    self.assertEqual(set(case["values"]), wanted, action["id"])
                    gui.steps(card, action["routes"][0], case["values"])  # every case translates

    def test_drafts_are_neither_released_nor_executable(self):
        released = {p.name.rsplit("-", 1)[0] for p in (ROOT / "dist" / "macos").glob("*.kbcard")}
        for folder in DRAFTS:
            card, _ = load(folder)
            self.assertNotIn(card["id"], released)
            route = card["actions"][0]["routes"][0]
            with self.assertRaises(runners.Blocked):
                runners.run(card, route, {}, ROOT)


class GuiTests(unittest.TestCase):
    CARD = {"app": {"id": "com.apple.calculator"}}
    ROUTE = {"kind": "hotkey", "keys": ["escape", "{expression}", "="]}

    def live(self, front):
        done = []
        answers = iter(front)
        gui.run(self.CARD, self.ROUTE, {"expression": "1+1"}, call=lambda _: next(answers),
                act=done.append, environ={gui.LIVE: "1"})
        return done

    def test_nothing_happens_without_the_opt_in(self):
        with self.assertRaises(gui.Refused):
            gui.run(self.CARD, self.ROUTE, {"expression": "1"}, call=self.fail, environ={})

    def test_logic_in_front_stops_before_the_first_step(self):
        with self.assertRaises(gui.Refused):
            self.live(["com.apple.logic10"])

    def test_keys_only_go_to_the_target_app(self):
        app = "com.apple.calculator"
        self.assertEqual([s["op"] for s in self.live(["x"] + [app] * 4)],
                         ["activate", "key", "type", "key"])
        with self.assertRaises(gui.Refused):
            self.live(["x", app, app, "com.apple.finder"])

    def test_combinations_and_urls(self):
        self.assertEqual(gui.combo("cmd++"), {"op": "key", "key": "+", "using": ["command down"]})
        self.assertEqual(gui.combo("opt+right")["code"], 124)
        with self.assertRaises(ValueError):
            gui.combo("hyper+x")
        route = {"kind": "url", "url": "https://maps.apple.com/search?query={query}"}
        self.assertEqual(gui.steps(self.CARD, route, {"query": "a&b c"})[0]["url"],
                         "https://maps.apple.com/search?query=a%26b%20c")
        bad = json.loads((ROOT / "drafts/macos/maps/card.json").read_text(encoding="utf-8"))
        bad["actions"][0]["routes"][0]["url"] = "https://example.com/{source}"
        with self.assertRaises(schema.CardError):
            schema.validate(bad)


if __name__ == "__main__":
    unittest.main()
