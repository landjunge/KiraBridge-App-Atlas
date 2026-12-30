"""Fixture-only path reports. No executable actions or new receipts."""

import copy
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from appatlas import evolution, navigation, refinement
from appatlas.schema import CardError, digest

ENV = digest("fixture")
KEY = "fixture/control"


def inventory():
    return {
        KEY: refinement.record(
            KEY,
            "web",
            {"function": digest("fixture/control")},
            {
                "steps": ["open", "read", "slow", "fallback"],
                "effect": "lesen",
                "result": {"kind": "value"},
                "side_effects": [],
                "safety": {},
                "verification": {"before": ["scope"], "after": ["target", "value"]},
                "gaps": [],
            },
        )
    }


def attempt(row, step, name):
    return {
        "format": "kb-card-attempt/1",
        "attempt": digest(name),
        "task": digest(["task", name]),
        "binding": row["binding"],
        "subject": digest([row["binding"], step]),
        "environment": ENV,
        "platform": "web",
        "state": "returned",
        "category": "none",
        "elapsed_ms": 1,
    }


def note(records, issue="ok", alternative=None):
    return {
        "issue": issue,
        "steps": [r["attempt"] for r in records],
        "alternative": alternative,
        "completed": True,
        "elapsed_ms": 500,
    }


def path(records, elapsed=100):
    return {
        "steps": [r["attempt"] for r in records],
        "scenario": digest("same-goal"),
        "independent": True,
        "elapsed_ms": elapsed,
        "states": [digest("start"), *[digest(i) for i in range(len(records) - 1)], digest("end")],
    }


def readback(row, record):
    return {
        "attempt": record["attempt"],
        "binding": record["binding"],
        "environment": record["environment"],
        "independent": True,
        "checks": dict.fromkeys(row["contract"]["verification"]["after"], True),
    }


def cycle(rows, records, *, checked=(), paths=(), prior=None, events=()):
    previous, old = prior or ({}, [])
    incoming = list(events)
    nav = navigation.collect(rows, previous, [records], incoming, old)
    checks = list(refinement.readbacks(rows, [readback(rows[KEY], r) for r in checked]))
    seen, _ = refinement.accumulate(rows, old, incoming + checks)
    navigation.finish(rows, nav, previous, checks, paths)
    return nav, seen


class Navigation(unittest.TestCase):
    def setUp(self):
        self.rows = inventory()
        self.a, self.b, self.c = [
            attempt(self.rows[KEY], s, s) for s in ("open", "read", "fallback")
        ]
        self.records = [self.a, self.b, self.c]
        self.b["note"] = note(self.records, "mask_miss", self.c["attempt"])

    def test_partial_path_not_lost_and_success_does_not_close_gap(self):
        nav, events = cycle(
            self.rows, self.records, checked=self.records, paths=[path(self.records)]
        )
        self.assertEqual(len(nav["segments"]), 2)
        self.assertFalse(nav["comparisons"])
        self.assertEqual({s["step"] for s in nav["segments"].values()}, {"open", "fallback"})
        draft = nav["drafts"][self.b["attempt"]]
        self.assertEqual((draft["last_confirmed"], draft["step"]), ([self.a["attempt"]], "read"))
        self.assertFalse(draft["executable"])
        delta = {"changes": {}}
        navigation.project(delta, self.rows, nav)
        self.assertEqual(delta["changes"][KEY]["open_steps"], ["read"])
        self.assertNotIn(self.a["attempt"], str(delta))
        same = cycle(self.rows, self.records, prior=(nav, events))
        self.assertEqual(same, (nav, events))
        problem = nav["active"][self.b["attempt"]]["signals"]["mask_miss"]
        fixed = {
            **readback(self.rows[KEY], self.b),
            "attempt": digest("new-check"),
            "resolves": problem,
        }
        fixed_events = list(refinement.readbacks(self.rows, [fixed]))
        resolved, _ = cycle(self.rows, [], prior=same, events=fixed_events)
        self.assertFalse(resolved["drafts"])
        self.assertEqual(resolved["active"][self.b["attempt"]]["status"], "investigated")
        self.assertEqual(resolved["segments"], nav["segments"])
        self.rows[KEY]["binding"] = digest("replacement")
        stale, _ = cycle(self.rows, [], prior=same)
        self.assertEqual(len(stale["historical"]), 3)
        self.assertEqual(stale["segments"], {})
        self.assertEqual(stale["drafts"], {})

    def test_subpaths_cannot_relabel_a_prior_transition(self):
        complete = path(self.records)
        prior = cycle(self.rows, self.records, checked=self.records, paths=[complete])
        prefix = path([self.a])
        with self.assertRaises(CardError):
            cycle(self.rows, [], prior=prior, paths=[prefix])
        prefix["states"] = complete["states"][:2]
        nav, _ = cycle(self.rows, [], prior=prior, paths=[prefix])
        self.assertEqual(nav["segments"], prior[0]["segments"])

    def test_legacy_alert_never_duplicates_the_automatic_record(self):
        source = {"package": digest("pkg"), "routes": {"adapter": digest("a")}}
        row = refinement.record(KEY, "macos", source, self.rows[KEY]["contract"])
        self.rows[KEY] = row
        self.a.update(
            binding=row["binding"],
            subject=next(iter(navigation.subjects(row))),
            platform="macos",
            state="unclear",
        )
        for category in ("uncertain", "mismatch"):
            self.a.update(category=category)
            alert = refinement.event(
                self.a["binding"],
                self.a["attempt"],
                "uncertain",
                ENV,
                readback=digest(category),
                subject=self.a["subject"],
            )
            for first in (([self.a], []), ([], [alert]), ([self.a], [alert])):
                initial = cycle(self.rows, first[0], events=first[1])
                linked = cycle(self.rows, [self.a], prior=initial, events=[alert])
                final = cycle(self.rows, [], prior=linked)
                self.assertEqual(len(final[1]), 1)
                self.assertEqual(final[0]["active"][self.a["attempt"]]["open"], [category])

    def test_checked_or_positive_notes_never_suffice(self):
        self.a.update(note=note([self.a]), state="checked")
        fake = refinement.event(self.a["binding"], self.a["attempt"], "observed", ENV)
        nav, _ = cycle(self.rows, [self.a], paths=[path([self.a])], events=[fake])
        self.assertFalse(nav["segments"])
        self.assertEqual(nav["active"][self.a["attempt"]]["status"], "reported")

    def test_conflicts_private_data_stale_or_unrelated_steps_are_rejected(self):
        for bad in (
            {"body": "private"},
            {"elapsed_ms": True},
            {"subject": ENV},
            {"note": {**note([self.a]), "issue": "click"}},
            {"environment": "device"},
        ):
            with self.subTest(bad=bad), self.assertRaises(CardError):
                cycle(self.rows, [{**self.a, **bad}])
        for bad in ({"elapsed_ms": 0}, {"independent": False}, {"states": ["private"]}):
            with self.assertRaises(CardError):
                cycle(self.rows, self.records, paths=[{**path(self.records), **bad}])
        with self.assertRaises(CardError):
            cycle(self.rows, self.records, paths=[path([self.a, self.c])])
        with self.assertRaises(CardError):
            cycle(self.rows, [*self.records, {**self.a, "state": "checked"}])
        with self.assertRaises(CardError):
            cycle(self.rows, [{**self.a, "environment": digest("other")}, self.b, self.c])
        with self.assertRaises(CardError):
            cycle(self.rows, self.records, checked=[{**self.a, "environment": digest("other")}])

    def test_one_delta_new_note_replay_and_updated_issue_invalidates_only_that_step(self):
        before = copy.deepcopy(self.records)
        before[1].pop("note")
        prior = cycle(self.rows, before, checked=before)
        nav, events = cycle(self.rows, {"records": [self.b], "next": 5, "more": False}, prior=prior)
        self.assertEqual(len(nav["drafts"]), 1)
        self.assertEqual(cycle(self.rows, before, prior=(nav, events)), (nav, events))
        with self.assertRaises(CardError):
            cycle(self.rows, [{**self.b, "note": note(self.records)}], prior=(nav, events))

    def test_search_miss_alone_does_not_create_mask(self):
        self.b["note"]["issue"] = "miss"
        nav, _ = cycle(self.rows, self.records)
        self.assertFalse(nav["drafts"])
        self.assertIn("expand_search_tests", self.rows[KEY]["warnings"])

    def test_fastest_is_end_to_end_and_requires_independent_repetitions(self):
        records, paths = [], []
        for i in range(2):
            for steps, total in ((["slow"], 500), (["open", "read"], 40)):
                run = [attempt(self.rows[KEY], s, [i, s]) for s in steps]
                run[-1]["note"] = note(run)
                records.extend(run)
                paths.append(path(run, total))
        once, _ = cycle(self.rows, records, checked=records, paths=paths[:2] * 2)
        self.assertFalse(once["comparisons"])
        nav, _ = cycle(self.rows, records, checked=records, paths=paths)
        (group,) = nav["comparisons"].values()
        self.assertEqual(group["candidates"][group["fewest"][0]]["steps"], 1)
        self.assertEqual(group["candidates"][group["fastest"][0]]["median_ms"], 40)
        self.assertFalse(group["automatic"])
        records[-1]["note"]["completed"] = False
        failed, _ = cycle(self.rows, records, checked=records, paths=paths)
        self.assertFalse(failed["comparisons"])
        self.assertTrue(failed["segments"])
        records[-1]["note"]["completed"] = True
        paths[-1]["scenario"] = digest("other")
        other, _ = cycle(self.rows, records, checked=records, paths=paths)
        self.assertFalse(other["comparisons"])

    def test_different_direct_route_suppresses_speculative_template(self):
        source = {
            "package": digest("pkg"),
            "routes": {"adapter": digest("a"), "script": digest("s")},
        }
        row = refinement.record("macos.fixture/do", "macos", source, self.rows[KEY]["contract"])
        self.rows[KEY] = row
        for record, subject in zip((self.a, self.b), navigation.subjects(row), strict=True):
            record.update(subject=subject, platform="macos", binding=row["binding"])
        self.b.update(note=note([self.b], "mask_miss"))
        nav, _ = cycle(self.rows, [self.a, self.b], checked=[self.a])
        self.assertFalse(nav["drafts"])
        self.assertEqual(nav["active"][self.b["attempt"]]["direct_candidates"], [self.a["attempt"]])


@unittest.skipUnless(importlib.util.find_spec("kirabridge"), "integration requires KiraBridge")
class Export(unittest.TestCase):
    def test_robot_delta_from_public_profile(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            src = Path(__file__).resolve().parents[1] / "sites"
            shutil.copytree(src / "github", d / "sites" / "github")
            for file in src.glob("*.json"):
                shutil.copyfile(file, d / "sites" / file.name)
            args = SimpleNamespace(
                dist=d / "dist",
                sites=d / "sites",
                cases=[d / "cases"],
                experience=[d / "page"],
                events=[],
                comparison=[],
                previous=None,
                out=d / "first",
            )
            key = "github/github.stand"
            row = evolution.corpus(args.dist, args.sites)[0][key]
            a = attempt(row, "github.stand", "fixture")
            a["note"] = note([a], "mask_miss")
            args.cases[0].write_text(
                json.dumps(
                    [
                        {
                            "platform": "web",
                            "app": "github",
                            "query": "GitHub Status",
                            "expected": [key],
                        }
                    ]
                )
            )
            args.experience[0].write_text(json.dumps({"records": [a], "next": 2, "more": False}))
            summary = evolution.improve(args)[0]
            self.assertEqual(
                (summary["new_receipts"], summary["attempts"], summary["surface_drafts"]), (0, 1, 1)
            )
            self.assertTrue((args.out / "surface-drafts" / (a["attempt"] + ".json")).is_file())
            report = evolution.previous(args.out)
            self.assertIn(key, report["recheck"])
            self.assertEqual(report["navigation"]["attempts"], [a])
            args.previous, args.out = args.out, d / "next"
            second = evolution.improve(args)[0]
            self.assertEqual((second["changed"], second["events"]), (0, 1))


class SurfaceCandidates(unittest.TestCase):
    def setUp(self):
        self.shared = {"binding": digest("binding"), "subject": digest("route"), "environment": ENV}
        self.sites = Path(__file__).resolve().parents[1] / "sites"
        self.view = {"dpr": 2, "zoom": 1, "breite": 1000, "hoehe": 500, "bildschirm": "PRIVATE"}

    def test_targeted_web_map_only_for_matched_reachable_public_anchors(self):
        from appatlas import surface_drafts as sd

        draft = {
            **self.shared,
            "platform": "web",
            "target": "github/github.suchen",
            "step": "github.suchen",
            "known_surfaces": [],
        }
        elements = [
            {
                "id": symbol,
                "art": symbol.split(".")[0],
                "relativ": [0.1, 0.2 * i, 0.2, 0.1],
                "frei": True,
                "im_bild": True,
                "bedienbar": True,
                "name": "PRIVATE",
            }
            for i, symbol in enumerate(("feld.suche", "knopf.finden", "link.private"))
        ]
        sample = {
            **self.shared,
            "direct_available": False,
            "state": "github.suchen",
            "host": "github.com",
            "view": self.view,
            "before": digest("same"),
            "after": digest("same"),
            "hit_test": True,
            "elements": elements,
        }
        card = sd.prepare(draft, sample, self.sites, {})
        self.assertEqual(len(card["elemente"]), 2)
        self.assertTrue(all(e["wirkung"] == "freigabe" for e in card["elemente"]))
        self.assertNotIn("private", repr(card).lower())
        for change in (
            {"after": ENV},
            {"host": "other.invalid"},
            {"elements": elements[:1]},
            {"direct_available": True},
            {"hit_test": False},
            {"binding": ENV},
            {"elements": elements + elements[:1]},
            {"elements": [dict(elements[0], bedienbar=False), elements[1]]},
            {"elements": [dict(elements[0], teilweise=True), elements[1]]},
        ):
            with self.assertRaises(CardError):
                sd.prepare(draft, {**sample, **change}, self.sites, {})

    def test_existing_kleinanzeigen_mask_never_overwritten(self):
        from appatlas import site
        from appatlas import surface_drafts as sd

        loaded = site.load("kleinanzeigen", self.sites)
        old = loaded["karten"]["start"]
        before = digest(old)
        draft = {
            **self.shared,
            "platform": "web",
            "target": "kleinanzeigen/schablone.karte",
            "step": "schablone.karte",
            "known_surfaces": [before],
        }
        specs = next(s["anker"] for s in loaded["site"]["zustaende"] if s["id"] == "start")
        elements = [
            dict(site.one(pattern, old["elemente"]), frei=True, im_bild=True, bedienbar=True)
            for pattern in specs.values()
        ]
        sample = {
            **self.shared,
            "direct_available": False,
            "state": "start",
            "host": "www.kleinanzeigen.de",
            "view": self.view,
            "before": digest("same"),
            "after": digest("same"),
            "hit_test": True,
            "elements": elements,
        }
        candidate = sd.prepare(draft, sample, self.sites, {})
        self.assertEqual(candidate["version"], old["version"] + 1)
        self.assertEqual(len(candidate["elemente"]), len(specs))
        self.assertEqual(digest(site.load("kleinanzeigen", self.sites)["karten"]["start"]), before)
        with self.assertRaises(CardError):
            sd.prepare({**draft, "known_surfaces": []}, sample, self.sites, {})

    def test_form_anchor_patterns_resolve_to_one_known_public_id(self):
        from appatlas import site
        from appatlas import surface_drafts as sd

        loaded = site.load("kleinanzeigen", self.sites)
        state = next(s for s in loaded["site"]["zustaende"] if s["id"] == "anzeige-formular")
        old = loaded["karten"][state["karte"]]
        draft = {
            **self.shared,
            "platform": "web",
            "target": "kleinanzeigen/anzeige.ausfuellen",
            "step": "anzeige.ausfuellen",
            "known_surfaces": [digest(old)],
        }
        elements = [
            dict(site.one(pattern, old["elemente"]), frei=True, im_bild=True, bedienbar=True)
            for pattern in state["anker"].values()
        ]
        # The saved page extends below the fold. Model a fully visible, tall viewport.
        for i, element in enumerate(elements):
            element["relativ"] = [0.1, 0.02 + i * 0.06, 0.2, 0.04]
        sample = dict(
            self.shared,
            direct_available=False,
            state=state["id"],
            host=loaded["site"]["host"],
            view=self.view,
            before=ENV,
            after=ENV,
            hit_test=True,
            elements=elements,
        )
        result = sd.prepare(draft, sample, self.sites, {})
        self.assertEqual([e["id"] for e in result["elemente"]], [e["id"] for e in elements])
        title = site.one("feld.titel*", elements)
        for invalid in (
            elements + [title],
            [dict(e, id="feld.titel-private") if e is title else e for e in elements],
            [e for e in elements if e is not title],
        ):
            with self.assertRaises(CardError):
                sd.prepare(draft, dict(sample, elements=invalid), self.sites, {})

    def test_targeted_desktop_map_needs_stable_window_and_scale(self):
        from test_window_service import APP, EXPECTED, OBS, SERVICE

        from appatlas import surface_drafts as sd

        draft = {
            **self.shared,
            "platform": "macos",
            "target": "macos.finder/get.file.size",
            "step": "adapter",
        }
        apps = {"macos.finder": APP}
        expected = {k: v for k, v in EXPECTED.items() if k != "sha256"}
        sample = {
            **self.shared,
            "direct_available": False,
            "view": self.view,
            "anchor": "size",
            "expected": dict(expected, platform="macos"),
            "before": SERVICE,
            "after": SERVICE,
            "observed": dict(OBS, elements=[dict(OBS["elements"][0], wirkung="bedienen")]),
        }
        candidate = sd.prepare(draft, sample, self.sites, apps)
        self.assertEqual(candidate["elemente"][0]["relativ"], [0.6, 0.2, 0.1, 0.2])
        for private in ("PRIVATE", "window_id", "pid", "display_id"):
            self.assertNotIn(private, repr(candidate))
        changed = copy.deepcopy(SERVICE)
        changed["windows"][0]["bounds"]["X"] += 60
        for change in (
            {"after": changed},
            {"view": dict(self.view, dpr=1)},
            {"view": dict(self.view, breite=2000)},
            {"anchor": "unrelated"},
        ):
            with self.assertRaises(CardError):
                sd.prepare(draft, {**sample, **change}, self.sites, apps)
