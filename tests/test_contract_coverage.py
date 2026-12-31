"""Cross-check only repository data. Never exercise apps or the live browser."""

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from appatlas import contracts, coverage, package, pathway, refinement, robot, schema, search, site, verify
from appatlas.contracts import catalog

ROOT = Path(__file__).resolve().parents[1]


def released(name, ident):
    folder = ROOT / "dist" / name.split(".")[0]
    path, = folder.glob(name + "-*.kbcard")
    item = package.read(path)
    meta = json.loads((folder / "search" / (path.stem + ".json")).read_bytes())
    return item, {
        "action": next(a for a in item["card"]["actions"] if a["id"] == ident),
        "entry": next(e for e in meta["actions"] if e["id"] == ident),
    }


def function(name):
    data = site.export(site.load("kleinanzeigen"))
    return next(f for f in data["funktionen"] if f["id"] == name)


class CoverageTests(unittest.TestCase):
    def test_exact_action_id_is_unique_or_requires_package_and_version(self):
        item, doc = released("macos.com.apple.addressbook", "set.address.country-code")
        self.assertEqual(refinement.desktop(item, doc)["contract"]["inputs"]["value"]["format"],
                         "two_letters")
        second = deepcopy(item)
        second["card"]["id"] = "macos.test.second"
        second["card"]["version"] = 5
        candidates = [item, second]
        with self.assertRaises(pathway.Stop) as why:
            pathway.find_action(candidates, doc["action"]["id"])
        key = "macos.test.second@5/set.address.country-code"
        self.assertIn(key, why.exception.choices)
        self.assertIs(pathway.find_action(candidates, key)[0], second)
        with self.assertRaises(pathway.Stop):
            pathway.find_action(candidates, key.replace("@5", "@4"))

    def test_new_verification_has_its_own_output_and_rejects_stale_success(self):
        from scripts.logic_live_check import untouched

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "partial.json").write_bytes(b"keep")
            self.assertNotEqual(robot.fresh_output(path), path)
            self.assertEqual((path / "partial.json").read_bytes(), b"keep")
        item, _ = released("macos.com.apple.logic10.live", "tracks")
        old = item["receipts"]
        r = next(r for r in old if r["action"] == "tracks")
        args = (r["host"], r["adapter"]["sha256"])
        self.assertIn(r, untouched(item["card"], old, set(), *args))
        self.assertNotIn(r, untouched(item["card"], old, {"tracks"}, *args))
        self.assertNotIn(r, untouched(item["card"], old, set(), dict(r["host"], build="other"), args[1]))

    def test_index_refresh_preserves_unknown_files_and_mask_bindings(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            folder = dist / "search"
            folder.mkdir()
            foreign = folder / "extra.json"
            foreign.write_bytes(b"{}")
            with self.assertRaises(schema.CardError):
                search.write(dist, ROOT / "cards")
            self.assertEqual(foreign.read_bytes(), b"{}")
            foreign.write_bytes(search.encode({"actions": [{"surfaces": [{"id": "m"}]}]}))
            entry = {"search": foreign.name, "search_sha256": schema.digest(foreign.read_bytes())}
            index = search.encode({"format": search.FORMAT, "entries": [entry]})
            (folder / "index.json").write_bytes(index)
            with self.assertRaises(schema.CardError):
                search.write(dist, ROOT / "cards")
            self.assertEqual((folder / "index.json").read_bytes(), index)
            with self.assertRaises(schema.CardError):
                coverage.check_index(dist, ROOT / "cards")

    def test_first_sample_precedes_sorting_and_is_not_a_repeat(self):
        samples = [80, 5, 2, 1, 3]
        self.assertEqual(verify.timing_metrics(samples),
                         {"cold_ms": 80, "p50_ms": 2.5, "p95_ms": 5})
        self.assertEqual(samples, [80, 5, 2, 1, 3])
        self.assertEqual(verify.timing_metrics([1.23], precision=2),
                         {"cold_ms": 1.23, "p50_ms": 1.23, "p95_ms": 1.23})
        for invalid in ([], [None], [True], [-1], [float("inf")], [3, float("nan")]):
            with self.assertRaises(schema.CardError):
                verify.timing_metrics(invalid)

    def test_inventory_and_all_bound_companions(self):
        result = coverage.report(ROOT)
        self.assertEqual(result["new_execution_evidence"], 0)
        self.assertEqual(result["paired_projections_checked"], 0)
        for platform, counts in result["coverage"].items():
            self.assertEqual(counts["open_result_types"], 0, platform)
        self.assertFalse({"metadata.read_as_state_change", "input.step_parameters_not_exported",
                          "verification.output_semantics", "effect.implicit_output",
                          "effect.multiple_step_outcomes"} & result["contract_gaps"].keys())
        self.assertIn("macos.plutil/lint", result["contract_gaps"]["effect.read_with_output"])
        self.assertIn("kleinanzeigen/suche.verwalten", result["website_drafts"])
        outside = result["outside_index"]["draft"]["outside_release"]
        self.assertTrue(outside)
        self.assertFalse([a for a in outside if a.startswith("macos.com.apple.logic10.live/")])
        self.assertIn("macos.com.apple.logic10.project/key", result["evidence"]["missing"]["cold_ms"])
        self.assertNotIn("macos.com.apple.logic10.live/tracks", result["evidence"]["missing"]["cold_ms"])
        self.assertIn("windows", result["index_sha256"])
        self.assertNotIn("no_archived_native_receipt", result["evidence"]["missing"])

    def test_fifteen_properties_and_their_sources(self):
        cases = {
            "addressbook": {"get.person.birth-date": "calendar_day",
                            "get.custom-date.value": "calendar_day"},
            "imageevents": {"get.image.bit-depth": "string", "get.image.color-space": "string",
                            "get.image.file-type": "string", "get.image.location": "string",
                            "get.image.resolution": "number_pair"},
            "mail": {"make.to_recipient": "draft_recipient", "get.signature.content": "string"},
            "reminders": {"get.list.color": "string", "get.list.emblem": "string"},
            "systemevents": {"get.property-list-item.kind": "string",
                             "get.property-list-item.value": "plist_value",
                             "get.xml-element.value": "string"},
            "terminal": {"get.tab.processes": "process_name"},
        }
        for app, actions in cases.items():
            for ident, expected in actions.items():
                with self.subTest(app=app, action=ident):
                    item, doc = released("macos.com.apple." + app, ident)
                    before = deepcopy(doc)
                    row = refinement.desktop(item, doc)
                    c = row["contract"]
                    self.assertEqual(doc, before)
                    self.assertEqual(c["result"]["value_type"], expected)
                    self.assertEqual(doc["entry"]["result"]["value_type"], expected)
                    self.assertTrue((ROOT / "appatlas" / c["result"]["source"]).is_file())
                    self.assertGreaterEqual(len(c["verification"]["after"]), 2)
                    for lang in ("de", "en"):
                        self.assertIn(c["lookup"][lang], doc["entry"]["keywords"][lang])
                    if ident == "make.to_recipient":
                        self.assertEqual(c["safety"]["publication"], "draft_only_never_send")
                        self.assertEqual(c["result"]["kind"], "state_change")
                    if ident == "get.tab.processes":
                        self.assertEqual(c["result"]["kind"], "list")

    def test_output_rules_do_not_follow_another_route_or_plan(self):
        item, doc = released("macos.sips", "crop-offset")
        first = refinement.desktop(item, doc)
        checks = first["contract"]["verification"]["output_plan"]
        self.assertNotIn("bild.png", str(checks))
        self.assertEqual(checks["check_shapes"][0][0]["oracle"], "image")
        self.assertEqual(first["contract"]["inputs"]["left"]["max_from"], "source.width-width")
        checks["check_shapes"].clear()
        self.assertTrue(refinement.desktop(item, doc)["contract"]["verification"]["output_plan"]
                        ["check_shapes"])
        action = doc["action"]
        self.assertIsNone(catalog.output(item["card"], dict(action, effect="read")))
        for receipt in item["receipts"]:
            if receipt["action"] == action["id"]:
                receipt["plan_sha256"] = "0" * 64
        stale = refinement.desktop(item, doc)
        self.assertIn("verification.output_semantics", stale["contract"]["gaps"])
        self.assertNotEqual(first["binding"], stale["binding"])
        self.assertNotIn("output_plan", stale["contract"]["verification"])

    def test_source_disposition_and_scope_are_not_execution_claims(self):
        for suffix, check in (("keep", "source_unchanged"), ("in-place", "old_source_absent")):
            item, doc = released("macos.gzip", "compress-" + suffix)
            c = refinement.desktop(item, doc)["contract"]
            self.assertIn(check, c["verification"]["after"])
            self.assertIn("destination_absent", c["verification"]["before"])
            self.assertEqual(c["result"]["suffix"], ".gz")
        item, doc = released("macos.com.apple.music", "set.eq-preset.preamp")
        c = refinement.desktop(item, doc)["contract"]
        self.assertEqual(c["references"]["object"]["lifetime_basis"], "conservative_policy")
        self.assertIn("input.value.bounds", c["gaps"])
        self.assertEqual(c["inputs"]["value"]["unit"], "dB")
        self.assertEqual(c["measurement"]["status"], "not_measured")

    def test_branch_fields_and_non_read_steps_remain_scoped(self):
        f = function("entwurf.verwalten")
        c = contracts.website("kleinanzeigen", f)
        outcomes = c["result"]["outcomes"]
        self.assertEqual(outcomes["entwurf.liste"]["kind"], "value")
        self.assertEqual(outcomes["entwurf.loeschen"]["kind"], "state_change")
        self.assertTrue(c["step_contracts"][-1]["inputs"]["entwurf"]["required"])
        f["ablauf"].reverse()
        changed = contracts.website("kleinanzeigen", f)
        self.assertIn("input.step_parameters_not_exported", changed["gaps"])
        self.assertNotIn("step_contracts", changed)
        for key, step in (("schablone.karte", "schablone.erfassen"),
                          ("nachrichten.lesen", "anfragen.lesen")):
            c = contracts.website("kleinanzeigen", function(key))
            self.assertEqual(c["safety"]["excluded_from_read"], [step])
            self.assertIn("effect.non_read_step_in_read_function", c["gaps"])

    def test_extra_step_cannot_inherit_a_release_or_known_result(self):
        f = function("anzeige.neu")
        f["ablauf"].insert(1, "entwurf.loeschen")
        c = contracts.website("kleinanzeigen", f)
        self.assertEqual(c["safety"]["publication"], "blocked_unknown_boundary")
        self.assertIn("release.invalid_boundary", c["gaps"])
        with self.assertRaises(schema.CardError):
            item, doc = released("windows.microsoft.windowsnotepad", "file.read_text")
            coverage.check_entry(item["card"], doc, {"result": {"kind": "file", "value_type": None}})
