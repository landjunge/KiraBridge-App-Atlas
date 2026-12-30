"""Private fixtures. No UI, OS privileges, browser or user state needed."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from appatlas import package, schema, search, site, webbot
from appatlas import window_service as ws
from appatlas.schema import CardError

ROOT = Path(__file__).resolve().parents[1]
APP = "com.apple.finder"
MASK = {
    "format": "kb-surface/1",
    "id": "test.info",
    "version": 1,
    "flaeche": {"art": "fenster", "id": APP, "name": "Finder"},
    "zustand": "info",
    "erfasst": "2026-12-30",
    "darstellung": {"breite": 640, "hoehe": 400, "dpr": 1, "zoom": 1, "bildschirm": None},
    "elemente": [
        {
            "id": "size",
            "art": "feld",
            "name": "Size",
            "funktion": "get.file.size",
            "wirkung": "bedienen",
            "relativ": [0.2, 0.1, 0.1, 0.2],
        }
    ],
}
EXPECTED = {
    "app_id": APP,
    "pid": 80,
    "window_id": 11,
    "started": "2.003",
    "sha256": schema.digest(MASK),
}
OBS = dict(
    EXPECTED,
    focused=True,
    dialog=False,
    state="info",
    bounds=[-750, -300, 1000, 500],
    elements=[
        {
            "id": "size",
            "art": "feld",
            "enabled": True,
            "frei": True,
            "relativ": [0.6, 0.2, 0.1, 0.2],
        }
    ],
)
ROW = {
    "window_id": 11,
    "owner_pid": 80,
    "application_start": "2.003",
    "on_screen": True,
    "layer": 0,
    "owner_bundle_id": APP,
    "revision": "frame1",
    "bounds": {"X": -750, "Y": -300, "Width": 1000, "Height": 500},
}
SERVICE = {
    "windows": [ROW],
    "truncated": False,
    "displays": [
        {
            "display_id": 1,
            "bounds": {"x": 0, "y": 0, "width": 900, "height": 800},
            "backing_scale": 1,
        },
        {
            "display_id": 2,
            "bounds": {"x": -800, "y": -400, "width": 800, "height": 800},
            "backing_scale": 2,
        },
    ],
}


class WindowService(unittest.TestCase):
    def test_inactive_test_panel_geometry_is_readable_but_not_actionable(self):
        panel = dict(SERVICE, windows=[dict(ROW, owner_active=False)])
        self.assertEqual(ws.frame(EXPECTED, panel)[0], OBS["bounds"])
        controls = Mock()
        with self.assertRaises(CardError):
            ws.resolve(MASK, "size", EXPECTED, lambda: panel, controls)
        controls.assert_not_called()
        with self.assertRaises(CardError):
            ws.project(MASK, "size", EXPECTED, OBS, SERVICE, panel)

    def test_no_coordinates_for_inactive_owner_mixed_units_or_session_swap(self):
        for bad in (
            dict(SERVICE, windows=[dict(ROW, owner_active=False)]),
            dict(SERVICE, coordinate_space="pixels"),
            {"result": dict(SERVICE, success=False)},
            dict(SERVICE, windows=[dict(ROW, coordinate_space="physical_screen_pixels")]),
            dict(SERVICE, success=False),
            dict(SERVICE, window=ROW),
            dict(
                SERVICE, displays=[*SERVICE["displays"], dict(SERVICE["displays"][0], display_id=2)]
            ),
        ):
            with self.assertRaises(CardError):
                ws.project(MASK, "size", EXPECTED, OBS, bad, bad)
        linux = dict(SERVICE, coordinate_space="compositor_logical", seat="seat0", session="A")
        target = dict(EXPECTED, platform="linux", seat="seat0", session="A")
        self.assertEqual(
            ws.project(MASK, "size", target, OBS, linux, linux)["center"], [-100, -150]
        )
        with self.assertRaises(CardError):
            ws.project(MASK, "size", target, OBS, linux, dict(linux, session="B"))

    def test_move_resize_reflow_and_second_display(self):
        order = []

        def windows():
            order.append("w")
            return {"result": SERVICE}

        def controls():
            order.append("c")
            return OBS

        actual = ws.resolve(MASK, "size", EXPECTED, windows, controls)
        self.assertEqual(order, ["w", "c", "w"])
        self.assertEqual(actual["center"], [-100, -150])
        self.assertEqual(actual["display_backing_pixels"], [1400, 500])
        self.assertEqual(actual["display_id"], 2)
        moved = deepcopy(SERVICE)
        moved["windows"][0].update(
            bounds={"X": 50, "Y": 100, "Width": 600, "Height": 200}, revision="r2"
        )
        actual = ws.project(
            MASK, "size", EXPECTED, dict(OBS, bounds=[50, 100, 600, 200]), moved, moved
        )
        self.assertEqual(actual["center"], [440, 160])
        self.assertEqual(actual["display_backing_pixels"], [440, 160])

    def test_refusals(self):
        (control,) = OBS["elements"]
        for change in (
            {"focused": False},
            {"dialog": True},
            {"state": "other"},
            {"pid": 4},
            {"bounds": [-750, -299, 1000, 500]},
            {"elements": [control, control]},
            {"elements": [dict(control, frei=False)]},
            {"elements": [dict(control, relativ=[False, 0.2, 0.2, 0.2])]},
        ):
            with self.assertRaises(CardError):
                ws.project(MASK, "size", EXPECTED, dict(OBS, **change), SERVICE, SERVICE)
        for after in (
            dict(SERVICE, windows=[dict(ROW, revision="r2")]),
            dict(SERVICE, displays=[]),
            dict(SERVICE, windows=[ROW, ROW]),
            dict(SERVICE, truncated=True),
            dict(SERVICE, windows=[dict(ROW, owner_bundle_id="other")]),
        ):
            with self.assertRaises(CardError):
                ws.project(MASK, "size", EXPECTED, OBS, SERVICE, after)
        with self.assertRaises(CardError):
            ws.project(dict(MASK, version=2), "size", EXPECTED, OBS, SERVICE, SERVICE)

    def test_physical_windows_and_logical_compositor(self):
        target = {"hwnd": "13", "pid": "8", "process_created_100ns": "999", "thread_id": "17"}
        identity = dict(
            EXPECTED, pid="8", started="999", window_id="13", platform="windows", thread_id="17"
        )
        row = {
            "target": target,
            "visible": True,
            "foreground": True,
            "minimized": False,
            "rect": {"x": -750, "y": -300, "width": 1000, "height": 500},
        }
        windows = {
            "windows": [row],
            "truncated": False,
            "coordinate_space": "physical_screen_pixels",
        }
        observed = {**OBS, **identity}
        result = ws.project(MASK, "size", identity, observed, windows, windows)
        self.assertEqual(result["center"], [-100, -150])
        self.assertNotIn("display_backing_pixels", result)
        with self.assertRaises(CardError):
            ws.project(
                MASK, "size", identity, observed, windows, dict(windows, coordinate_space="dip")
            )
        linux = dict(SERVICE, coordinate_space="compositor_logical")
        got = ws.project(MASK, "size", dict(EXPECTED, platform="linux"), OBS, linux, linux)
        self.assertEqual(got["unit"], "compositor_logical")

    def test_real_companion_no_evidence_or_layout_copy(self):
        directory = ROOT / "dist/macos"
        name = next(directory.glob("macos.com.apple.finder-*.kbcard")).stem + ".json"
        data = json.loads(search.files(directory, ROOT / "cards", [MASK])[name])
        act = next(a for a in data["actions"] if a["id"] == "get.file.size")
        (binding,) = act.pop("surfaces")
        self.assertEqual(binding["sha256"], EXPECTED["sha256"])
        self.assertEqual(binding["anchor"], "size")
        self.assertNotIn("relativ", binding)
        self.assertEqual(data, json.loads((directory / "search" / name).read_bytes()))
        with self.assertRaises(CardError):
            search.bind([data], [MASK, MASK])

    def test_mask_binds_only_the_latest_finder_package(self):
        source = package.read(next((ROOT / "dist/macos").glob("macos.com.apple.finder-*.kbcard")))
        with TemporaryDirectory() as tmp:
            for v in (9, 10):
                card = dict(source["card"], version=v)
                Path(tmp, f"finder-{v}.kbcard").write_bytes(package.build(card, source["receipts"]))
            for prefix in ("", card["id"] + "/"):
                mask = deepcopy(MASK)
                mask["elemente"][0]["funktion"] = prefix + "get.file.size"
                files = search.files(tmp, ROOT / "cards", [mask])
                self.assertEqual(len(json.loads(files["index.json"])["entries"]), 2)
                for v in (9, 10):
                    entry = json.loads(files[f"finder-{v}.json"])
                    action = next(a for a in entry["actions"] if a["id"] == "get.file.size")
                    self.assertEqual([s["anchor"] for s in action.get("surfaces", [])],
                                     ["size"] if v == 10 else [])
            with self.assertRaisesRegex(CardError, "duplicate card version"):
                search.bind([entry, deepcopy(entry)], [mask])

    def test_existing_web_mask_single_tab_read(self):
        loaded = site.load("kleinanzeigen", ROOT / "sites")
        mask = loaded["karten"]["start"]
        answer = {
            "ok": True,
            "im_reiter": 7,
            "karte": "start",
            "version": mask["version"],
            "passt": True,
            "surface_sha256": schema.digest(mask),
            "abgleich": {
                "window_service": "stimmt überein",
                "sicher": "berechnet",
                "einheit": "Punkte",
            },
            "elemente": [{"id": "feld.was-suchst-du", "sichtbar": True, "bildschirm": [200, 300]}],
        }
        bridge = Mock()
        bridge.call.return_value = answer
        service = dict(
            SERVICE, windows=[dict(ROW, title="PRIVATE", owner_bundle_id="com.google.Chrome")]
        )
        args = (loaded, bridge, "start", "suchwort", 7, service)
        self.assertEqual(webbot.locate(*args)["center"], [200, 300])
        self.assertEqual(bridge.call.call_count, 1)
        self.assertEqual(bridge.call.call_args.args[0], "schablone.karte")
        self.assertNotIn("PRIVATE", str(bridge.call.call_args))
        for change in (
            {"im_reiter": 8},
            {"surface_sha256": "wrong"},
            {"abgleich": {}},
            {"elemente": [dict(answer["elemente"][0], bedienbar=False)]},
            {"elemente": [dict(answer["elemente"][0], grund="abgeschnitten")]},
            {"elemente": [dict(answer["elemente"][0], im_bild=False)]},
            {"elemente": answer["elemente"] * 2},
        ):
            bridge.call.return_value = {**answer, **change}
            with self.assertRaises((webbot.Stopped, CardError)):
                webbot.locate(*args)
