"""Regression tests for the robot. No live application, browser, profile or bridge required."""

import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from appatlas import (competition, inventory, package, pathway, release, robot, schema,
                      site, status, survey, verify, webbot, work)
from appatlas.library import Library

ROOT = Path(__file__).resolve().parents[1]
HOST = {"platform": "macos", "os": "15.7.4", "arch": "x86_64", "locale": "de",
        "app_id": "com.apple.cp", "version": "15.7.4", "build": "24G517"}


def copy_route(card, route, values, cwd):
    src, dst = Path(values["source"]), Path(values["target"])
    accepted = src.exists() and not dst.exists()
    if accepted:
        dst.write_bytes(src.read_bytes())
    return {"accepted": accepted, "metrics": {"ms": 10}}


def example():
    card = next(competition.candidates("file.copy", HOST))
    plan = competition.fixture("file.copy", "cp")
    a = card["actions"][0]
    proof = competition.trial(card, HOST, plan, copy_route)
    return card, a, a["routes"][0], plan, proof


class Changes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_cycle_is_bounded_and_reports_removed_inputs(self):
        from appatlas.__main__ import parser, execute

        dest = self.root / "dist/macos"
        dest.mkdir(parents=True)
        for tool in ("ditto", "unzip"):
            original = next((ROOT / "dist/macos").glob("macos." + tool + "-*.kbcard"))
            (dest / original.name).write_bytes(original.read_bytes())
        release.sums(dest)
        desktop = self.root / "demo.desktop"
        desktop.write_text("[Desktop Entry]\nName=Demo\nActions=Go;\n[Desktop Action Go]\nName=Go\n")
        args = ["robot", "work", str(desktop), "--budget", "7", "--dist", str(dest.parent),
                "--sites", str(self.root / "sites"), "--out"]
        previous = self.root / "before"
        with patch.object(competition, "local_host", return_value=HOST), \
                patch.object(competition, "trial") as dispatch:
            first, ok = execute(parser().parse_args([*args, str(previous)]))
            self.assertFalse(ok)
            self.assertEqual(first["new_trials"], 0)
            matches = first["archive_matches"]["archive.extract"]
            self.assertEqual(matches["macos.trial.unzip.archive.extract"],
                             ["macos.unzip/extract-all/cli"])
            self.assertEqual(matches["macos.trial.ditto.archive.extract"],
                             ["macos.ditto/extract-zip/cli"])
            rows = survey.read(previous / "audit.json")["rows"]
            entry = next(r for r in rows if r["key"] == "macos.ditto/extract-zip/cli")
            self.assertIn("macos.unzip/extract-all/cli", entry["alternatives_to_test"])
            desktop.write_text("[Desktop Entry]\nName=Demo\n")
            second, _ = execute(parser().parse_args(
                [*args, str(self.root / "after"), "--previous", str(previous)]))
            self.assertEqual(second["recheck"], 0)
            self.assertEqual(len(second["inventories"][0]["removed"]), 1)
            dispatch.assert_not_called()

    def test_implementation_match_is_stricter_than_capability(self):
        card = next(competition.candidates("file.copy", HOST))
        action = card["actions"][0]
        route = action["routes"][0]
        row = {**action, "key": "other", "way": route, "platform": "macos",
               "app_id": card["app"]["id"]}
        for change in ({"way": {**route, "args": ["-p", *route["args"]]}},
                       {"on_existing": "replace"}, {"app_id": "unrelated"},
                       {"params": {"source": action["params"]["source"],
                                   "target": {"kind": "directory", "type": "output_file"}}}):
            groups = work.associate([{**row, **change}], HOST, False)
            self.assertEqual(groups["file.copy"][card["id"]], [])

    def test_static_contracts_are_discovery_only_and_empty_apps_remain_open(self):
        from appatlas.discover import declarations
        part = declarations({"CFBundleDocumentTypes": [
            {"CFBundleTypeRole": "Editor", "LSItemContentTypes": ["public.text"]},
            {"CFBundleTypeRole": "Editor", "CFBundleTypeExtensions": ["txt"]},
            {"CFBundleTypeRole": "None", "CFBundleTypeExtensions": ["pdf"]}],
            "NSServices": [{"NSMessage": "Translate"}], "NSUserActivityTypes": ["Continue"]})
        self.assertEqual(len(part["functions"]), 3)
        self.assertEqual(len(part["functions"][0]["detail"]), 2)
        desktop = self.root / "example.desktop"
        desktop.write_text("[Desktop Entry]\nName=Example\n")
        report = survey.scan(desktop, self.root)
        self.assertEqual(report["open"], ["inventory/no_documented_functions"])
        desktop.write_text("[Desktop Entry]\nName=Example\nMimeType=text/plain;\n")
        updated = survey.scan(desktop, self.root, previous=report)
        self.assertEqual(updated["removed"], report["open"])
        self.assertEqual(updated["counts"]["with_current_receipt"], 0)

    def test_installed_windows_identity_is_bound_to_the_executable(self):
        from types import SimpleNamespace

        exe = self.root / "explorer.exe"
        exe.write_bytes(b"fixture")
        install = SimpleNamespace(platform="win32", path=str(exe), app_id="Microsoft.Windows.Explorer",
                                  name="Explorer", version="1", build="2")
        with patch.object(survey, "interfaces", return_value=[]):
            report = survey.scan(exe, ROOT / "dist", installation=install)
            self.assertEqual(report["target"]["id"], install.app_id)
            self.assertEqual(report["app"]["build"], "2")
            self.assertEqual(report["packages"][0]["id"], "windows.microsoft.windows.explorer")
            self.assertGreater(report["counts"]["registered"], 0)
            self.assertEqual(report["new_trials"], 0)
            install.path = str(self.root / "different.exe")
            with self.assertRaises(schema.CardError):
                survey.scan(exe, ROOT / "dist", installation=install)

    def test_scoped_windows_manifest_and_linux_dbus(self):
        path = self.root / "AppxManifest.xml"
        path.write_text('<Package xmlns="urn:demo"><Identity Name="Example" Version="1.2"/>'
                        '<Applications><Application Id="Play"><Extensions><Extension>'
                        '<Protocol Name="abc"/><FileType>.wav</FileType></Extension></Extensions>'
                        '</Application></Applications></Package>')
        report = survey.scan(path, self.root)
        self.assertEqual(report["target"], {"platform": "windows", "id": "Example"})
        self.assertEqual(report["counts"]["documented"], 3)
        self.assertEqual(report["new_trials"], 0)
        self.assertIsNone(report["counts"]["complete_inventory"])
        path = self.root / "test.desktop"
        path.write_text("[Desktop Entry]\nName=App\nActions=Save;\n[Desktop Action Save]\nName=Save\n")
        xml = self.root / "dbus.xml"
        xml.write_text('<node><interface name="test.Example"><method name="Play"/>'
                       '<property name="Scale" type="s" access="read"/></interface></node>')
        linux = survey.scan(path, self.root, introspection=xml)
        self.assertEqual(linux["target"]["platform"], "linux")
        self.assertEqual(linux["counts"]["documented"], 3)
        with self.assertRaises(schema.CardError):
            survey.scan(path, self.root, previous=report)
        xml.write_text(xml.read_text().replace('type="s"', 'type="i"'))
        after = survey.scan(path, self.root, previous=linux, introspection=xml)
        self.assertEqual(after["recheck"], ["discover/dbus.property.test.Example.Scale"])
        self.assertEqual(survey.scan(path, self.root, previous=after, introspection=xml)["recheck"], [])

    def test_dependencies_and_removals(self):
        rows = [{"key": k, "needs_work": False, "pins": {"plan": "x"}, "depends_on": d}
                for k, d in (("read", []), ("write", ["read"]), ("export", ["write"]), ("other", []))]
        before = survey.finish("linux", "a", copy.deepcopy(rows))
        rows[0]["pins"]["plan"] = "y"
        self.assertEqual(survey.finish("linux", "a", rows, before)["recheck"],
                         ["read", "write", "export"])
        after = survey.finish("linux", "a", rows[1:], before)
        self.assertEqual(after["removed"], ["read"])
        self.assertEqual(after["recheck"], ["write", "export"])

    def test_window_rebinds_after_resize_and_refuses_ambiguity(self):
        card = copy.deepcopy(next(iter(site.load("kleinanzeigen")["karten"].values())))
        card["flaeche"].update(art="fenster", id="a")
        entry = card["elemente"][0]
        entry.update(wirkung="bedienen", relativ=[0.1, 0.1, 0.5, 0.5], enabled=True)
        observed = copy.deepcopy(entry)
        del entry["enabled"]
        expected = {"pid": 7, "window_id": 19, "app_id": "a", "started": "time"}
        live = {**expected, "focused": True, "dialog": False, "bounds": [10, 20, 200, 400],
                "elements": [observed]}
        self.assertEqual(survey.window_anchor(card, entry["id"], expected, live), [30, 60, 100, 200])
        for change in ({"started": "other"}, {"window_id": 3}, {"focused": False},
                       {"dialog": True}, {"elements": [observed, observed]}):
            with self.assertRaises(schema.CardError):
                survey.window_anchor(card, entry["id"], expected, {**live, **change})

    def test_web_change_selects_only_consumers_and_proofs_are_append_only(self):
        loaded = site.load("kleinanzeigen")
        loaded.update(ordner=self.root, belege=[])
        before = survey.web_report(loaded)
        state = loaded["site"]["zustaende"][0]
        loaded["karten"][state["karte"]]["elemente"][0]["relativ"][0] += 0.01
        after = survey.web_report(loaded, before)
        expected = {"flow/" + f["id"] for f in loaded["site"]["funktionen"]
                    if state["id"] in f["zustaende"]}
        self.assertEqual(set(after["recheck"]), {"state/" + state["id"], *expected})
        function = loaded["site"]["funktionen"][0]
        for ok in (True, False):
            webbot.record(loaded, function["id"], "chatgpt", ok, "Ergebnis separat kontrolliert", "x")
        self.assertEqual(len(list((self.root / "belege").glob("*.json"))), 2)
        self.assertEqual(site.standing(loaded["site"], function, loaded["belege"])["gescheitert"],
                         ["chatgpt"])
        shape = webbot.proof(loaded["site"], function, "live", True, "Nur Antwortfelder", "x",
                             basis="response")
        self.assertEqual(site.standing(loaded["site"], function, [shape])["stufe"], "entwurf")

    def test_web_revision_and_display_changes_recheck_only_dependent_flows(self):
        loaded = site.load("kleinanzeigen")
        before = survey.web_report(loaded)
        expected = {"state/start"} | {"flow/" + f["id"] for f in loaded["site"]["funktionen"]
                                      if "start" in f["zustaende"]}
        self.assertGreater(len(expected), 1)
        mask = loaded["karten"]["start"]
        for field in ("version", "dpr", "zoom", "breite", "hoehe"):
            with self.subTest(field=field):
                target = mask if field == "version" else mask["darstellung"]
                target[field] += 1
                after = survey.web_report(loaded, before)
                self.assertEqual(set(after["recheck"]), expected)
                self.assertEqual(survey.web_report(loaded, after)["recheck"], [])
                before = after

    def test_real_archives_and_bridge_metadata_do_not_become_new_trials(self):
        path = next((ROOT / "dist/windows").glob("*explorer*.kbcard"))
        bridge = survey.bridge_index({"results": [{"card_id": "windows.microsoft.windows.explorer",
                                                   "action_id": "file.copy", "available": True,
                                                   "status": "approved", "parameters": ["wrong"]}]})
        result = survey.scan(path, path.parent, bridge=bridge)
        row = next(r for r in result["rows"] if r.get("bridge"))
        self.assertIn("bridge contract or availability", row["issues"])
        self.assertNotEqual(row["state"], "approved")
        self.assertEqual(result["new_trials"], 0)

    def test_equal_observations_in_one_clock_tick_remain_append_only(self):
        loaded = site.load("discord")
        loaded.update(ordner=self.root, belege=[])
        function = loaded["site"]["funktionen"][0]
        with patch.object(webbot, "stamp", return_value="2026-01-02T00:00:00Z"):
            for _ in range(3):
                webbot.record(loaded, function["id"], "chatgpt", False,
                              "Ergebnis separat kontrolliert", "x", ms=0)
        paths = list((self.root / "belege").glob("*.json"))
        self.assertEqual(len(paths), 3)
        self.assertEqual([survey.read(p) for p in paths], loaded["belege"])
        self.assertEqual(len({p.read_bytes() for p in paths}), 1)

    def test_release_refuses_same_version_before_dispatch(self):
        manifest = ROOT / "cards/macos/cp"
        card = survey.read(manifest / "card.json")
        dest = self.root / "macos" / f"macos.cp-{card['version']}.kbcard"
        dest.parent.mkdir()
        original = package.build(card, [{"historic": True}], b"icon")
        dest.write_bytes(original)
        with patch.object(release, "verify") as called, self.assertRaises(schema.CardError):
            release.release(manifest, self.root, "1", "2")
        called.assert_not_called()
        self.assertEqual(original, dest.read_bytes())

    def test_current_requires_all_actions_in_the_right_package(self):
        old = package.read(next((ROOT / "dist/macos").glob("macos.cp-*.kbcard")))
        lib = Library(self.root)
        lib.add(package.build(old["card"], old["receipts"][:1]))
        provider = type("App", (), {"bundle": self.root})
        app = {**old["card"]["app"], "version": HOST["version"], "build": HOST["build"]}
        with patch.object(robot.discover, "macos_app", return_value=(app, [], [])), \
             patch.object(robot.discover, "host", return_value=dict(HOST)):
            self.assertFalse(robot.current(lib, provider))

    def test_archive_history_keeps_receipts_and_one_active_route_per_key(self):
        folder = self.root / "dist/macos"
        folder.mkdir(parents=True)
        old = package.read(next((ROOT / "dist/macos").glob("macos.cp-*.kbcard")))
        for v in (9, 10):
            card = {**old["card"], "version": v}
            (folder / f"cp-{v}.kbcard").write_bytes(package.build(card, old["receipts"]))
        release.sums(folder)
        catalog = []
        report = survey.audit(folder.parent, self.root / "sites", catalog=catalog)
        self.assertEqual([i["card"]["version"] for i in catalog], [10])
        self.assertEqual(report["history"][0]["version"], 9)
        self.assertEqual(report["history"][0]["receipts"], len(old["receipts"]))
        self.assertEqual(report["counts"]["actions"], len(card["actions"]))
        self.assertFalse(report["errors"])
        self.assertEqual(report["new_trials"], 0)
        (folder / "cp-9.kbcard").write_bytes((folder / "cp-10.kbcard").read_bytes())
        self.assertEqual(survey.audit(folder.parent, self.root / "sites")["errors"][0]["file"],
                         "cp-9.kbcard")


class Evidence(unittest.TestCase):
    def test_partial_patch_preserves_old_contracts_and_receipts(self):
        old = package.read(next((ROOT / "dist/macos").glob("macos.cp-*.kbcard")))
        card = copy.deepcopy(old["card"])
        card["actions"] = card["actions"][:1]
        card["version"] += 1
        new, receipts = robot.preserve(old, card, [{"new": 1}])
        self.assertEqual(new["actions"], old["card"]["actions"])
        self.assertEqual(receipts[:-1], old["receipts"])
        card["actions"][0]["routes"][0]["args"].insert(0, "-n")
        with self.assertRaises(schema.CardError):
            robot.preserve(old, card, [])
        self.assertEqual(new["actions"], old["card"]["actions"])

    def test_simulation_and_carried_are_never_fresh(self):
        card, a, route, plan, proof = example()
        self.assertEqual(proof["cases"]["collision"], "pass")
        self.assertFalse(competition.qualified(proof, card, plan, HOST))
        # Test-only fixtures for status rules, never written or imported.
        proof.update(mode="native", carried={"reason": "reviewed"})
        self.assertEqual(status.route_status(card, a, route, [proof], HOST, trusted=True), "carried")
        result = inventory.coverage({"app": card["app"], "sources": [], "functions": [
            {"id": a["id"], "state": "documented"}]}, card, [proof], host=HOST)
        self.assertEqual((result["verified"], result["carried"]), ([], [a["id"]]))
        self.assertFalse(competition.qualified(proof, card, plan, HOST))

    def test_rejects_failed_later_proof_foreign_host_and_bad_binding(self):
        card, a, route, plan, proof = example()
        proof.update(mode="native", utc="2026-01-01T00:00:00+00:00")
        self.assertTrue(competition.qualified(proof, card, plan, HOST))
        failed = {**proof, "cases": {"positive": "uncertain"}, "utc": "2026-01-02T00:00:00Z"}
        self.assertEqual(status.route_status(card, a, route, [failed, proof], HOST), "unverified")
        self.assertEqual(status.missing_evidence(card, [proof]), [])
        for history in ([proof, failed], [failed, proof]):
            self.assertEqual(status.missing_evidence(card, history), [a["id"]])
        newer = {**proof, "utc": "2026-01-03T00:00:00Z"}
        self.assertEqual(status.missing_evidence(card, [newer, failed, proof]), [])
        incomplete = {**failed, "oracle": None, "plan_sha256": None}
        row = survey.route_row({"card": card, "receipts": [proof, incomplete]},
                               a, route, HOST, {}, {}, {})
        self.assertEqual(row["state"], "unverified")
        self.assertFalse(any(e["matches"] for e in row["evidence"]))
        self.assertFalse(competition.qualified(proof, card, plan, {**HOST, "os": "new"}))
        for change in ({"route": "wrong"}, {"action": None}, {"ack_reliable": False},
                       {"samples": []}, {"plan_sha256": "wrong"}, {"variants": True}):
            self.assertFalse(competition.qualified({**proof, **change}, card, plan, HOST))
        del proof["action"]
        self.assertFalse(competition.qualified(proof, card, plan, HOST))

    def test_uncertain_stops_alternatives_and_budget_stops_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(competition, "local_host",
                                                               return_value=HOST):
            calls = []

            def uncertain(*args):
                calls.append(1)
                raise verify.Uncertain("timeout")

            result = competition.compare(Path(tmp) / "one", runner=uncertain)
            self.assertEqual(len(calls), 1)
            self.assertTrue(result["uncertain"])
            with self.assertRaises(schema.CardError):
                competition.compare(Path(tmp) / "retry", previous=Path(tmp) / "one", runner=uncertain)
            small = competition.compare(Path(tmp) / "small", budget=7, runner=uncertain)
            self.assertEqual((small["spent"], len(calls)), (0, 1))
            self.assertFalse(list(Path(tmp).rglob("*.kbcard")))

    def test_false_ack_and_control_damage_never_qualify(self):
        card, a, route, plan, _ = example()

        def liar(card, route, values, cwd):
            reply = copy_route(card, route, values, cwd)
            return {**reply, "accepted": True}

        def messy(card, route, values, cwd):
            reply = copy_route(card, route, values, cwd)
            (Path(values["source"]).parents[1] / "B/probe.bin").write_bytes(b"damaged")
            return reply

        self.assertFalse(competition.trial(card, HOST, plan, liar)["ack_reliable"])
        self.assertEqual(competition.trial(card, HOST, plan, messy)["cases"]["positive"], "fail")
        self.assertIn(4, pathway.audit(card, [competition.trial(card, HOST, plan, copy_route)]))

    def test_contract_grouping_excludes_overwrite_and_foreign_platform(self):
        card, a, _, _, _ = example()
        other = {**a, "on_existing": "replace"}
        self.assertNotEqual(survey.contract(card, a), survey.contract(card, other))
        self.assertNotEqual(survey.contract(card, a), survey.contract({**card, "platform": "linux"}, a))
        for platform, count in (("windows", 1), ("linux", 2), ("macos", 2)):
            cards = list(competition.candidates("file.copy", {**HOST, "platform": platform}))
            self.assertEqual(len(cards), count)
            if platform == "linux":
                cards[0]["actions"][0]["routes"][0]["args"].insert(0, "-f")
                with self.assertRaises(schema.CardError):
                    schema.validate(cards[0])
