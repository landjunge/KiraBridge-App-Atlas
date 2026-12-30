"""Public packages and synthetic inputs only. No desktop, network or adapters invoked."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from appatlas import package, site
from appatlas.contracts import desktop, website

ROOT = Path(__file__).resolve().parents[1]


def released(path):
    card = package.read(path)["card"]
    companion = path.parent / "search" / (path.stem + ".json")
    meta = {}
    if companion.exists():
        meta = {a["id"]: a for a in json.loads(companion.read_text("utf-8"))["actions"]}
    for action in card["actions"]:
        yield card, action, meta.get(action["id"], {})


def contract(key, action):
    platform = key.split(".")[0]
    path, = (ROOT / "dist" / platform).glob(key + "-*.kbcard")
    return next(desktop(card, a, meta) for card, a, meta in released(path) if a["id"] == action)


def web_function(key, action):
    exported = site.export(site.load(key))
    return next(f for f in exported["funktionen"] if f["id"] == action)


class ContractTests(unittest.TestCase):
    def assert_contract(self, c):
        self.assertNotEqual(c["operation"], "unknown")
        self.assertTrue(c["terms"])
        self.assertTrue(all(isinstance(x, str) and x for x in c["terms"] + c["gaps"]))
        self.assertEqual(c["measurement"]["status"], "not_measured")
        self.assertEqual(c["verification"]["independent"], "required")
        self.assertTrue(c["verification"]["after"] or "verification.postcondition" in c["gaps"])
        self.assertFalse(c["safety"]["automatic_retry"])
        self.assertEqual(c["safety"]["rollback"], "not_offered")
        self.assertEqual(c["safety"]["on_ambiguity"], "stop_and_disambiguate")
        self.assertEqual(json.loads(json.dumps(c, allow_nan=False)), c)

    def test_all_released_contracts_are_descriptive_and_do_not_mutate_sources(self):
        platforms = set()
        for path in sorted((ROOT / "dist").glob("*/*.kbcard")):
            for card, action, meta in released(path):
                before = deepcopy((action, meta))
                c = desktop(card, action, meta)
                platforms.add(c["platform"])
                self.assertEqual((action, meta), before)
                self.assertEqual(c["effect"], action["effect"])
                self.assert_contract(c)
                if "on_existing" in action:
                    self.assertEqual(c["safety"]["on_existing"], action["on_existing"])
        self.assertTrue({"macos", "windows"} <= platforms)
        for path in sorted((ROOT / "sites").glob("*/site.json")):
            data = site.export(site.load(path.parent.name))
            for function in data["funktionen"]:
                before = deepcopy(function)
                c = website(data["website"], function)
                self.assertEqual(function, before)
                self.assertEqual(c["effect"], function["wirkung"])
                self.assert_contract(c)
                if c["effect"] == "freigabe":
                    self.assertEqual(c["safety"]["publication"], "explicit_human_release_only")
                    self.assertIn("independent_account_readback", c["verification"]["after"])

    def test_file_name_and_two_kinds_of_size(self):
        finder = "macos.com.apple.finder"
        rename = contract(finder, "set.file.name")
        self.assertEqual(rename["operation"], "rename_file")
        self.assertEqual(rename["references"]["object"]["by"], "posix_path")
        self.assertIn("same_file_identity_at_new_name", rename["verification"]["after"])
        self.assertIn("destination_absent", rename["verification"]["before"])
        for key, basis in [("size", "logical_length"), ("physical-size", "allocated_storage")]:
            result = contract(finder, "get.file." + key)["result"]
            self.assertEqual((result["value_type"], result["unit"], result["basis"]),
                             ("integer", "byte", basis))
            self.assertEqual(result["missing"], "report_absence_separately")

    def test_append_prevents_duplicate_section_after_interruption(self):
        c = contract("macos.com.apple.notes.text", "append")
        self.assertEqual(c["effect"], "destructive")
        self.assertIn("rewrites_entire_note", c["side_effects"])
        self.assertIn("formatting_may_change", c["side_effects"])
        self.assertEqual(c["references"]["note"]["by"], "id_or_exact_title")
        self.assertIn("requested_suffix_added_exactly_once", c["verification"]["after"])
        self.assertIn("check_exact_suffix_before_new_decision", c["verification"]["on_interruption"])

    def test_list_children_and_ambiguous_names_across_accounts(self):
        c = contract("macos.com.apple.reminders", "script.delete.list")
        ref = c["references"]["object"]
        self.assertIn("account", ref["scope"])
        self.assertEqual((ref["by"], ref["object_class"]), ("id", "list"))
        self.assertIn("inventory_child_reminder_ids", c["verification"]["before"])
        self.assertIn("reconcile_all_child_reminders", c["verification"]["after"])
        self.assertIn("deletion.child_disposition", c["gaps"])

    def test_calendar_day_and_timestamp_are_not_missing_dates(self):
        for prop, kind in [("allday-due-date", "calendar_day"), ("due-date", "timestamp")]:
            result = contract("macos.com.apple.reminders", "get.reminder." + prop)["result"]
            self.assertEqual(result["value_type"], kind)
            self.assertEqual(result["missing"], "no_due_date_never_midnight")
        c = contract("macos.com.apple.ical", "get.event.start-date")
        self.assertEqual(c["references"]["calendar"]["by"], "name")
        self.assertIn("calendar", c["references"]["object"]["scope"])

    def test_draft_is_not_a_sent_mail(self):
        c = contract("macos.com.apple.mail", "set.outgoing_message.subject")
        self.assertEqual(c["safety"]["publication"], "draft_only_never_send")
        self.assertIn("same_draft_still_unsent", c["verification"]["after"])

    def test_child_references_and_live_project_scope(self):
        contact = contract("macos.com.apple.addressbook", "get.email.value")
        self.assertEqual(contact["references"]["object"]["object_class"], "person")
        self.assertEqual(contact["references"]["item"]["object_class"], "email")
        live = contract("macos.com.apple.logic10.live", "tracks")
        self.assertEqual(live["result"]["scope"], "visible_headers_only")
        saved = contract("macos.com.apple.logic10.project", "sample-rate")
        self.assertEqual(saved["result"]["unit"], "Hz")
        self.assertEqual(saved["result"]["basis"], "saved_project")

    def test_notepad_overwrites_existing_content_and_must_check_disk(self):
        c = contract("windows.microsoft.windowsnotepad", "file.write_text")
        self.assertEqual(c["operation"], "replace_file_text")
        self.assertEqual(c["safety"]["on_existing"], "replace_existing_file_only")
        self.assertIn("basename_not_already_open", c["verification"]["before"])
        self.assertIn("independently_decode_saved_file", c["verification"]["after"])
        self.assertIn("file.encoding_preservation", c["gaps"])

    def test_actual_windows_interfaces_and_units(self):
        image = contract("windows.microsoft.paint", "image.resize")
        self.assertEqual(image["interfaces"], ["system_drawing"])
        self.assertEqual(image["inputs"]["width"]["unit"], "px")
        self.assertEqual(image["inputs"]["height"]["max"], 20000)
        move = contract("windows.microsoft.windows.explorer", "file.move")
        copy = contract("windows.microsoft.windows.explorer", "file.copy")
        self.assertIn("old_source_absent", move["verification"]["after"])
        self.assertIn("source_unchanged", copy["verification"]["after"])
        calc = contract("windows.microsoft.windowscalculator", "math.divide")
        self.assertIn("b_nonzero", calc["verification"]["before"])
        self.assertEqual(calc["result"]["format"], "de_decimal_display")

    def test_draft_release_interruption_and_missing_gate(self):
        form = web_function("kleinanzeigen", "anzeige.ausfuellen")
        draft = website("kleinanzeigen", form)
        self.assertEqual(draft["safety"]["publication"], "draft_only_never_send")
        self.assertIn("nothing_submitted_or_sent", draft["verification"]["after"])
        publish = web_function("kleinanzeigen", "anzeige.neu")
        c = website("kleinanzeigen", publish)
        self.assertIn("lookup_same_release", c["verification"]["on_interruption"])
        self.assertIn("new_listing_matches_approved_draft", c["verification"]["after"])
        publish["ablauf"].pop()
        self.assertIn("release.invalid_boundary", website("kleinanzeigen", publish)["gaps"])
        form["ablauf"].append("anzeige.veroeffentlichen")
        self.assertEqual(website("kleinanzeigen", form)["safety"]["publication"],
                         "blocked_unknown_boundary")

    def test_historical_level_cannot_authorize_or_promote_an_action(self):
        f = web_function("ebay", "ebay.gebot")
        self.assertEqual(website("ebay", f), website("ebay", dict(f, geprueft="chatgpt")))
        self.assertEqual(website("ebay", f)["safety"]["publication"], "no_real_bid")

    def test_linux_synthetic_desktop_and_cli_contracts_are_separate(self):
        card = {"platform": "linux", "app": {"id": "test.synthetic"}}
        action = {"id": "inspect", "effect": "read", "params": {}, "title": "inspect",
                  "routes": [{"kind": "accessibility"}]}
        ui = desktop(card, action, {})
        self.assertIn("linux.desktop_backend_unverified", ui["gaps"])
        self.assertIn("verify_at_spi_bus_and_unique_role", ui["verification"]["before"])
        cli = desktop(card, dict(action, routes=[{"kind": "cli"}]), {})
        self.assertNotIn("window", cli["references"])
        self.assertIn("resolve_executable_on_target_host", cli["verification"]["before"])
        self.assertIn("result.kind", cli["gaps"])
        both = desktop(card, dict(action, routes=[{"kind": "cli"}, {"kind": "visual"}]), {})
        self.assertIn("route.ambiguous", both["gaps"])

    def test_examples_are_not_ingested_and_wrong_metadata_fails(self):
        card = {"platform": "macos", "app": {"id": "test.synthetic"}}
        action = {"id": "inspect", "title": "Inspect", "effect": "read", "params": {},
                  "routes": [{"kind": "cli"}]}
        self.assertNotIn("example text", str(desktop(card, action, {"examples": ["example text"]})))
        with self.assertRaises(ValueError):
            desktop(card, action, {"id": "other"})
