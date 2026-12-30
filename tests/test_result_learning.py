"""Focused regressions from the macOS comparison. No application or user data."""

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from appatlas import competition, contracts, evolution, package, pathway, refinement, schema, site

ROOT = Path(__file__).resolve().parents[1]
A, B, C = "a" * 64, "b" * 64, "c" * 64


def released(card, action):
    item = package.read(next((ROOT / "dist").glob(f"*/*{card}-*.kbcard")))
    selected = next(a for a in item["card"]["actions"] if a["id"] == action)
    return item, selected


class ResultLearning(unittest.TestCase):
    def test_move_reads_the_exact_notes_container_never_repeats_the_write(self):
        item, action = released("com.apple.notes", "script.move.note")
        values = {"object": "note-id", "container": "target-id"}
        for ok, value, confirmed in [
            (True, "target-id", True),
            (True, "source-id", False),
            (False, "target-id", False),
            (True, True, False),
        ]:
            read = Mock(return_value={"accepted": ok, "value": value})
            got = pathway.verify(
                item["card"], action, action["routes"][0], values, {"value": "target-id"}, read
            )
            self.assertEqual(
                got, ("container_only" if confirmed else "container_unconfirmed", False)
            )
            self.assertFalse(pathway.checkable(item["card"], action))
            self.assertEqual(read.call_count, 1)
            reader, way, args = read.call_args.args
            self.assertEqual(
                (reader["id"], way["command"], args),
                ("get.note.container", "get", {"object": "note-id"}),
            )

    def test_label_numbers_are_distinct_from_lock_booleans(self):
        for field, requested, wrong in (("locked", True, 1), ("label-index", 1, True)):
            item, action = released("com.apple.finder", "set.file." + field)
            for value, matches in [(wrong, False), (requested, True)]:
                reader = Mock(return_value={"accepted": True, "value": value})
                args = (
                    item["card"],
                    action,
                    action["routes"][0],
                    {"object": "file", "value": requested},
                    {},
                    reader,
                )
                self.assertEqual(pathway.verify(*args), ("readback", matches))

    def test_advice_requires_platform_specific_outcomes(self):
        for card, action, check in (
            ("com.apple.notes", "set.note.body", "rendered_plaintext_matches_requested_text"),
            ("com.apple.notes.text", "move", "note_id_absent_from_source"),
            ("com.apple.finder", "set.folder.label-index", "numeric_label_index_matches"),
            (
                "microsoft.windows.explorer",
                "file.copy",
                "reopen_exact_destination_and_check_volume",
            ),
        ):
            item, target = released(card, action)
            before = copy.deepcopy(target)
            c = contracts.desktop(item["card"], target, {})
            self.assertIn(check, c["verification"]["after"])
            self.assertEqual(before, target)
        fn = next(
            f for f in site.export(site.load("ebay"))["funktionen"] if f["id"] == "ebay.suchen"
        )
        checks = contracts.website("ebay", fn)["verification"]
        self.assertIn("distinguish_exact_empty_results_from_suggestions", checks["after"])
        local = site.export(site.load("kleinanzeigen"))["funktionen"]
        draft = next(f for f in local if f["id"] == "entwurf.verwalten")
        contract = contracts.website("kleinanzeigen", draft)
        self.assertEqual(contract["safety"]["publication"], "local_only_never_submit")

    def test_linux_copy_families_require_new_file_and_exact_command(self):
        host = {
            "platform": "linux",
            "version": "1",
            "build": "test",
            "arch": "x86_64",
            "locale": "de",
        }
        cards = list(competition.candidates("file.copy", host))
        self.assertEqual(len(cards), 2)
        for card in cards:
            action = card["actions"][0]
            c = contracts.desktop(card, action, {})
            self.assertIn("destination_bytes_match_source_snapshot", c["verification"]["after"])
            self.assertIn("reject_symlink_or_same_inode", c["verification"]["before"])
            action["capability"] = "file.read"
            with self.assertRaises(schema.CardError):
                schema.validate(card)

    def test_partial_or_failed_checks_never_turn_into_confirmation(self):
        rows = {"k": {"binding": A, "contract": {"verification": {"after": ["id", "body"]}}}}
        base = {
            "binding": A,
            "environment": B,
            "attempt": C,
            "independent": True,
            "checks": {"id": True},
        }

        def assess(**updates):
            return next(refinement.readbacks(rows, [{**base, **updates}]))

        self.assertEqual(assess()["outcome"], "uncertain")
        self.assertEqual(assess(checks={"id": False})["outcome"], "mismatch")
        good = {"id": True, "body": True}
        self.assertEqual(assess(checks=good, independent=False)["outcome"], "uncertain")
        self.assertEqual(assess(checks=good)["outcome"], "observed")
        with self.assertRaises(schema.CardError):
            refinement.accumulate(rows, [assess()], [assess(checks={"body": True})])
        for bad in (
            {"binding": C},
            {"checks": {"private": True}},
            {"checks": {"body": 1}},
            {"independent": "true"},
            {"content": "private"},
        ):
            with self.assertRaises(schema.CardError):
                assess(**bad)

    @unittest.skipUnless(importlib.util.find_spec("kirabridge"), "requires matching KiraBridge")
    def test_acknowledgement_to_followup_to_discovery_no_installation(self):
        from kirabridge.appcards import execute, search

        if not hasattr(execute, "review_write"):
            self.skipTest("requires write feedback support in KiraBridge")
        item, action = released("com.apple.notes", "set.note.body")
        plan = {
            "card": item["card"],
            "action": action,
            "route": action["routes"][0],
            "package_sha256": item["sha256"],
            "values": {"value": "PRIVATE"},
        }
        acknowledged = {"success": True, "value": "PRIVATE"}
        self.assertFalse(execute.review_write(plan, acknowledged, "readback"))
        for raw in (None, "reply_only", "not_confirmed"):
            status = execute.review_write(plan, acknowledged, raw)
            self.assertFalse(status["result_confirmed"])
            self.assertFalse(status["automatic_retry"])
            self.assertNotIn("PRIVATE", json.dumps(status))
        record = {"alert": status["atlas_alert"], "environment": B}
        doc = search.document(item["card"], action, {})
        row = refinement.desktop(item, doc)
        key = row["key"]
        rows = {key: row}
        previous = {"rows": copy.deepcopy(rows)}
        for bad in (
            dict(record, payload="private"),
            dict(record, alert=dict(record["alert"], subject=C)),
        ):
            with self.assertRaises(schema.CardError):
                list(refinement.alerts(rows, previous, [bad]))
        with self.assertRaises(schema.CardError):
            list(refinement.alerts({key: dict(row, binding=A)}, previous, [record]))
        events = list(refinement.alerts(rows, previous, [record, record]))
        old, lost = refinement.accumulate(rows, [], events)
        self.assertEqual((len(old), lost), (1, 0))
        self.assertEqual(row["warnings"], ["reconcile_before_retry"])
        attempt = record["alert"]["attempt"]
        self.assertEqual(row["experience"][B]["open_routes"], {attempt: plan["route"]["id"]})
        with self.assertRaises(schema.CardError):
            refinement.accumulate(rows, [], [dict(old[0], subject=A)])
        probe = {
            "platform": "macos",
            "app": item["card"]["id"],
            "query": doc["title"]["de"],
            "expected": [key],
        }
        delta, _ = evolution.reindex(rows, {"macos": [(item, [doc])]}, [], [probe], [])
        self.assertEqual(delta["changes"][key]["warnings"], row["warnings"])
        self.assertNotIn("PRIVATE", json.dumps(delta))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "evolution.json").write_text(json.dumps(delta))
            from kirabridge.appcards import advice

            catalog = search.Catalog([(item, [doc])], advice.stamp(root))
            self.assertEqual(catalog.review[key], ("reconcile_before_retry",))
        checks = dict.fromkeys(row["contract"]["verification"]["after"], True)
        observation = {
            "binding": row["binding"],
            "environment": B,
            "attempt": C,
            "independent": True,
            "checks": checks,
            "resolves": attempt,
        }
        for bad in (dict(observation, independent=False), dict(observation, checks={})):
            with self.assertRaises(schema.CardError):
                list(refinement.readbacks(rows, [bad]))
        closed = list(refinement.readbacks(rows, [observation]))
        history, _ = refinement.accumulate(rows, old, closed)
        self.assertEqual([e["outcome"] for e in history], ["uncertain", "reconciled"])
        self.assertEqual(row["warnings"], [])
        self.assertEqual(row["experience"][B]["open"], [])
