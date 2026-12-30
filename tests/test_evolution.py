"""No installation, live user events, execution receipts or real app access."""

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from appatlas import evolution as ev
from appatlas import refinement as ref
from appatlas.schema import CardError, digest

ROOT = Path(__file__).resolve().parents[1]
A, B, C = "a" * 64, "b" * 64, "c" * 64


class Evidence(unittest.TestCase):
    def setUp(self):
        self.rows = {"current": {"binding": A}}
        self.event = ref.event(A, B, "uncertain", C)

    def test_duplicates_conflicts_and_targeted_resolution(self):
        old, lost = ref.accumulate(self.rows, [], [self.event] * 2)
        self.assertEqual((len(old), lost), (1, 0))
        self.assertEqual(self.rows["current"]["warnings"], ["reconcile_before_retry"])
        with self.assertRaises(CardError):
            ref.accumulate(self.rows, old, [dict(self.event, outcome="observed")])
        success = ref.event(A, C, "observed", C, elapsed_ms=12)
        ref.accumulate(self.rows, old, [success])
        self.assertTrue(self.rows["current"]["warnings"])
        reconciled = ref.event(A, A, "reconciled", C, resolves=B)
        for k in ("binding", "environment"):
            with self.assertRaises(CardError):
                ref.accumulate(self.rows, old, [{**reconciled, k: B}])
        events, _ = ref.accumulate(self.rows, old, [success, reconciled])
        self.assertFalse(self.rows["current"]["warnings"])
        self.assertEqual(self.rows["current"]["experience"][C]["p95_ms"], 12)
        new = {"current": {"binding": B}}
        self.assertEqual(ref.accumulate(new, events, [success]), (events, 3))
        self.assertNotIn("experience", new["current"])

    def test_no_private_payloads_or_invalid_measurements(self):
        for extra in (
            {"query": "sensitive"},
            {"path": "sensitive"},
            {"outcome": "approved"},
            {"elapsed_ms": False},
            {"elapsed_ms": float("inf")},
            {"elapsed_ms": -1},
            {"attempt": "not an opaque id"},
        ):
            with self.assertRaises(CardError):
                ref.accumulate(self.rows, [], [{**self.event, **extra}])

    def test_negative_or_regression_outweighs_a_new_top_hit(self):
        good = {"actual": ["k"], "rank": 1}
        missing = {"actual": [], "rank": 0}
        cases = [{"expected": ["k"]}, {"expected": []}, {"expected": ["k"]}]
        gain, losses = ev.gate(
            {"k": {}}, cases, [missing, missing, good], [good, dict(good, rank=0), missing]
        )
        self.assertEqual((gain, losses), ({"k"}, [1, 2]))

    def test_preference_needs_complete_independent_repetitions(self):
        fast = {
            "a": {"p95_ms": 10, "p50_ms": 9, "receipt": A},
            "b": {"p95_ms": 15, "p50_ms": 8, "receipt": B},
        }
        again = {k: {**v, "receipt": digest(v)} for k, v in fast.items()}

        def review(second, warning=False, partial=False):
            groups = {
                "copy": {
                    "targets": {"a": ["x"], "b": []},
                    "runs": [fast, second],
                    "incomplete": partial,
                }
            }
            ev.decide(groups, {"x": {"warnings": ["reconcile"] if warning else []}})
            return groups["copy"]["preferred"]

        self.assertEqual(review(again), "a")
        self.assertIsNone(review(fast))
        self.assertIsNone(review(again, True))
        self.assertIsNone(review(again, partial=True))
        self.assertIsNone(review({"b": again["b"]}))
        self.assertIsNone(review(dict(again, a=dict(again["a"], p95_ms=14.9))))

    def test_terms_are_binding_specific_and_limited(self):
        key = "macos.com.apple.finder/get.file.size"
        row = ref.record(key, "macos", {"package": A}, {"terms": []})
        patch = {"binding": row["binding"], "terms": ["Dateilänge"], "warnings": []}
        self.assertEqual(ref.overlay(row, {key: patch})[0], ["Dateilänge"])
        for bad in ({"binding": A}, {"terms": ["publish now"]}, {"warnings": ["approved"]}):
            self.assertEqual(ref.overlay(row, {key: {**patch, **bad}}), ([], []))


@unittest.skipUnless(importlib.util.find_spec("kirabridge"), "integration requires KiraBridge")
class Cycle(unittest.TestCase):
    def test_web_cycle_new_subject_stale_event_no_receipt_changes(self):
        import shutil

        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            shutil.copytree(ROOT / "sites" / "github", d / "sites" / "github")
            for file in (ROOT / "sites").glob("*.json"):
                shutil.copyfile(file, d / "sites" / file.name)
            cases = [
                {
                    "platform": "web",
                    "app": "github",
                    "query": "Gibt es eine Betriebsstörung?",
                    "expected": ["github/github.stand"],
                },
                {
                    "platform": "web",
                    "app": "github",
                    "query": "Bitte nichts veröffentlichen",
                    "expected": [],
                },
            ]
            (d / "cases").write_text(json.dumps(cases))
            args = SimpleNamespace(
                dist=d / "dist",
                sites=d / "sites",
                cases=[d / "cases"],
                events=[],
                comparison=[],
                previous=None,
                out=d / "first",
            )
            first = ev.improve(args)[0]
            key = "github/github.stand"
            row = ev.previous(args.out)["rows"][key]
            self.assertGreater(first["after"]["top1"], first["before"]["top1"])
            self.assertEqual(first["after"]["abstained"], 1)
            event = ref.event(row["binding"], B, "wrong_target", C)
            (d / "events").write_text(json.dumps([event, event]))
            args.events = [d / "events"]
            args.previous, args.out = args.out, d / "second"
            second = ev.improve(args)[0]
            queue = ev.previous(args.out)["recheck"]
            self.assertEqual(queue[key]["open_by_environment"], {C: [B]})
            self.assertEqual(queue[key]["checks"], row["contract"]["verification"]["after"])
            self.assertEqual(
                (second["changed"], second["events"], second["new_receipts"]), (1, 1, 0)
            )
            args.previous, args.out = args.out, d / "third"
            self.assertEqual(ev.improve(args)[0]["changed"], 0)
            with self.assertRaises(FileExistsError):
                ev.improve(args)
            (args.out / "evolution.json").write_text("{}")
            with self.assertRaises(CardError):
                ev.previous(args.out)
            bad = copy.deepcopy(ev.previous(args.previous))
            bad["events"] = []
            (args.previous / "report.json").write_text(json.dumps(bad))
            with self.assertRaises(CardError):
                ev.previous(args.previous)


class PairedFeedback(unittest.TestCase):
    def setUp(self):
        from appatlas.flow_feedback import observations

        self.importer = observations
        self.snapshot = {"rows": {"example/id": {"platform": "web", "binding": A}}}
        cases = [
            {"id": str(n), "targets": ["example/id"], "steps": ["search"], "expected": {"count": 5}}
            for n in range(10)
        ]
        trials = [
            {
                "id": case["id"],
                "method": method,
                "cycle": 0,
                "layout": layout,
                "clicks": 1,
                "status": "confirmed",
                "success": True,
                "result": {"count": 5},
                "steps": [
                    {
                        "index": 0,
                        "expected": "search",
                        "actual": "search",
                        "attempts": [{"found": True, "locate_ms": 7}],
                    }
                ],
            }
            for case in cases
            for method in ("cards", "vision")
            for layout in (0, 1)
        ]
        self.group = {
            "suite": A,
            "driver": B,
            "binary": C,
            "closed": True,
            "cases": cases,
            "trials": trials,
        }
        self.report = {
            "format": "kb-flow-benchmark/1",
            "protocol": "paired-layouts-one-reobserve/1",
            "utc": "2026-12-30",
            "repeats": 1,
            "code": {},
            "host": {},
            "groups": {"web": self.group},
        }

    def test_only_card_locate_times_enter_history(self):
        observed = list(self.importer(self.report, self.snapshot))
        self.assertEqual(len(observed), 20)
        self.assertEqual(len({x["attempt"] for x in observed}), 20)
        self.assertTrue(all(x["elapsed_ms"] == 7 for x in observed))
        self.group["trials"][0].update(success=False, status="not_located")
        self.assertEqual(next(self.importer(self.report, self.snapshot))["outcome"], "mask_miss")
        self.group["trials"].pop()
        with self.assertRaises(CardError):
            list(self.importer(self.report, self.snapshot))

    def test_no_claim_when_result_wrong_or_snapshot_missing(self):
        self.group["trials"][0]["result"]["count"] = 6
        with self.assertRaises(CardError):
            list(self.importer(self.report, self.snapshot))
        with self.assertRaises(CardError):
            list(self.importer(self.report, {}))


class Results(unittest.TestCase):
    def test_competing_size_routes_never_interchange(self):
        from appatlas import competition as co

        host = {"platform": "macos", "version": "1", "build": "1", "arch": "x86_64", "locale": "de"}
        contracts = {
            co.result_contract(c, co.fixture("file.size", c["app"]["name"]))
            for c in co.candidates("file.size", host)
        }
        self.assertEqual(len(contracts), 2)
        copies = {
            co.result_contract(c, co.fixture("file.copy", c["app"]["name"]))
            for c in co.candidates("file.copy", host)
        }
        self.assertEqual(len(copies), 1)
