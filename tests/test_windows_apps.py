"""Windows cards without Windows: packages, status and the refusals before dispatch.
The native evidence is in dist/windows; a replaced shell here is a simulation."""

import unittest
from pathlib import Path

from appatlas import package, status, winapps
from appatlas.jxa import Blocked, Uncertain
from appatlas.winapps import files

DIST = Path(__file__).parents[1] / "dist/windows"
CALC = {"adapter": "windows.calculator", "operation": "add", "params": {"a": "{a}", "b": "{b}"}}


def never(_):
    raise AssertionError("must not be dispatched")


class WindowsApps(unittest.TestCase):
    def test_packages_carry_native_evidence_for_this_code(self):
        packages = sorted(DIST.glob("*.kbcard"))
        self.assertEqual(len(packages), 4)
        for path in packages:
            loaded = package.read(path)
            card = loaded["card"]
            build = card["compat"]["builds"][0]
            adapter = card["actions"][0]["routes"][0]["adapter"]
            runner = files if adapter in files.SCRIPTS else winapps
            host = {"platform": "windows", "app_id": card["app"]["id"], "arch": "x86_64",
                    "locale": "de", **build,
                    "adapters": {adapter: runner.fingerprint(adapter)}}
            for action in card["actions"]:
                with self.subTest(path.name, action=action["id"]):
                    got = status.route_status(card, action, action["routes"][0],
                                              loaded["receipts"], host)
                    self.assertEqual(got, "reported")
            other = {**host, "build": "1.0"}
            self.assertEqual(status.route_status(card, card["actions"][0],
                                                 card["actions"][0]["routes"][0],
                                                 loaded["receipts"], other), "recheck")

    def test_bad_input_is_refused_before_dispatch(self):
        for value in ("12a", "1;calc", "", "--5", "1.000"):
            with self.subTest(value), self.assertRaises(Blocked):
                winapps.run(CALC, {"a": value, "b": "1"}, never)

    def test_explorer_and_paint_refuse_bad_paths_names_and_sizes(self):
        bad = [{"file": "relativ.txt"}, {"file": "C:\\a\\..\\b"}, {"folder": "\\\\server\\x"},
               {"name": "a\\b"}, {"name": "x."}, {"width": "0"}, {"height": "-1"}, {"x": "1.5"}]
        for values in bad:
            route = {"adapter": "windows.explorer", "operation": "list",
                     "params": {n: "{%s}" % n for n in values}}
            with self.subTest(values), self.assertRaises(Blocked):
                files.run(route, values, never)

    def test_values_travel_as_data_only(self):
        text = winapps.script("windows.notepad", "write_text", {"text": "'; Remove-Item x; '"})
        self.assertNotIn("Remove-Item x", text)

    def test_no_reply_is_uncertain_and_blocked_stays_blocked(self):
        values = {"a": "1", "b": "2"}
        with self.assertRaises(Uncertain):
            winapps.run(CALC, values, lambda _: "")
        with self.assertRaises(Blocked):
            winapps.run(CALC, values, lambda _: '{"blocked":"target_not_unique"}')


if __name__ == "__main__":
    unittest.main()
