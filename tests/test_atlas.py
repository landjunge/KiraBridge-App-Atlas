import copy
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from appatlas import catalog, discover, inventory, package, schema, status
from appatlas.library import Library
from appatlas.runners import Uncertain
from appatlas.verify import verify

ROOT = Path(__file__).resolve().parents[1]
CARD = json.loads((ROOT / "cards/macos/textutil/card.json").read_text(encoding="utf-8"))
PLAN = json.loads((ROOT / "cards/macos/textutil/plan.json").read_text(encoding="utf-8"))
ACTION = CARD["actions"][0]
HOST = {"platform": "macos", "os": "15.7.4", "arch": "x86_64", "locale": "de",
        "app_id": "com.apple.textutil", "version": "15.7.4", "build": "24G517"}


def fake(card, route, values, cwd):
    source = Path(values["source"])
    if not source.is_file():
        return {"accepted": False, "metrics": {"ms": 1.0}}
    Path(values["target"]).write_bytes(source.read_bytes())
    return {"accepted": True, "metrics": {"ms": 1.0}}


def run_trial(runner=fake, card=CARD, plan=PLAN):
    return verify(card, ACTION["id"], "cli", plan[ACTION["id"]], HOST, runner=runner)


def receipt(mode, card=CARD):
    """Test data only: relabels a simulated run to exercise the status rules."""
    return {**run_trial(card=card), "mode": mode}


def state(receipts, host=HOST, **trust):
    return status.route_status(CARD, ACTION, ACTION["routes"][0], receipts, host, **trust)


class CardTests(unittest.TestCase):
    def test_rejects_code_and_unknown_fields(self):
        for change in ({"kind": "shell"}, {"script": "x"}, {"tool": "../bin/sh"},
                       {"args": ["{unknown}"]}):
            card = copy.deepcopy(CARD)
            card["actions"][0]["routes"][0].update(change)
            with self.subTest(change=change), self.assertRaises(schema.CardError):
                schema.validate(card)

    def test_package_is_deterministic_and_rejects_hostile_members(self):
        receipts = [receipt("simulated")]
        data = package.build(CARD, receipts)
        self.assertEqual(data, package.build(CARD, receipts))
        for name in ("../x", "run.sh", "receipts/" + "0" * 64 + ".json"):
            out = io.BytesIO(data)
            with zipfile.ZipFile(out, "a") as archive:
                archive.writestr(name, "{}")
            with self.subTest(name=name), self.assertRaises(schema.CardError):
                package.load(out.getvalue())
        with self.assertRaises(schema.CardError):
            package.load(b"not a zip")


class TrialTests(unittest.TestCase):
    def test_simulation_never_counts_as_native(self):
        result = run_trial()
        self.assertEqual(("simulated", 5, 5), (result["mode"], result["runs"], result["passed"]))
        self.assertEqual("unverified", state([result]))

    def test_two_stages_and_signed_trust(self):
        native, bridge = receipt("native"), receipt("kirabridge")
        self.assertEqual("reported", state([native, bridge]))
        self.assertEqual("native_verified", state([native], trusted=True))
        self.assertEqual("approved", state([native, bridge], trusted=True))
        self.assertEqual("blocked", state([native, bridge], trusted=True, revoked=True))
        self.assertEqual("recheck", state([native], {**HOST, "build": "24H1"}))
        self.assertEqual("incompatible", state([native], {**HOST, "locale": "fr"}))

    def test_changed_route_voids_receipt(self):
        card = copy.deepcopy(CARD)
        card["actions"][0]["routes"][0]["args"].append("-noload")
        self.assertEqual("unverified", state([receipt("native", card)]))

    def test_uncertain_stops_after_one_call(self):
        calls = []

        def hang(*args):
            calls.append(1)
            raise Uncertain("timeout")

        result = run_trial(hang)
        self.assertEqual((1, "uncertain"), (len(calls), result["cases"]["positive"]))
        self.assertNotIn("negative", result["cases"])

    def test_wrong_result_and_collateral_change_fail(self):
        def liar(card, route, values, cwd):
            return {"accepted": True, "metrics": {"ms": 1.0}}

        def messy(card, route, values, cwd):
            (cwd / "B/quelle.txt").write_text("changed")
            return fake(card, route, values, cwd)

        for runner in (liar, messy):
            self.assertEqual("fail", run_trial(runner)["cases"]["positive"])

    def test_false_success_report_is_recorded(self):
        def always_ok(card, route, values, cwd):
            fake(card, route, values, cwd)
            return {"accepted": True, "metrics": {"ms": 1.0}}

        result = run_trial(always_ok)
        self.assertEqual(("pass", False), (result["cases"]["negative"], result["ack_reliable"]))

    def test_paths_stay_in_test_folder(self):
        plan = copy.deepcopy(PLAN)
        plan[ACTION["id"]]["positive"]["values"]["target"] = "../escape.html"
        with self.assertRaises(schema.CardError):
            run_trial(plan=plan)

    @unittest.skipUnless(sys.platform == "darwin", "native macOS tool")
    def test_native_textutil(self):
        result = verify(CARD, ACTION["id"], "cli", PLAN[ACTION["id"]], HOST)
        self.assertEqual("native", result["mode"])
        self.assertEqual({"pass"}, set(result["cases"].values()))


@unittest.skipUnless(shutil.which("ssh-keygen"), "OpenSSH required")
class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.key = self.tmp / "key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key)],
                       check=True)
        public = self.key.with_suffix(".pub").read_text().split()[:2]
        self.signers = self.tmp / "signers"
        self.signers.write_text("reviewer " + " ".join(public) + "\n")
        self.library = Library(self.tmp / "lib")
        self.source = self.tmp / "catalog"

    def publish(self, *cards, **extra):
        packages = [package.build(c, [receipt("native", c)]) for c in cards]
        catalog.publish(self.source, "macos", packages, self.key, **extra)

    def update(self):
        return catalog.update(self.library, self.source, "macos", self.signers, "reviewer",
                              ["com.apple.textutil"])

    def version(self):
        return self.library.select(HOST)[0]["version"]

    def test_install_rollback_revoke_and_replay(self):
        self.publish(CARD)
        self.assertEqual(["macos.textutil"], self.update())
        self.publish({**CARD, "version": 2})
        old = (self.source / "macos/index.json").read_bytes()
        old_sig = (self.source / "macos/index.json.sig").read_bytes()
        self.update()
        self.assertEqual(2, self.version())
        self.assertEqual(1, self.library.rollback("macos", "macos.textutil"))
        self.update()
        self.assertEqual(1, self.version(), "refresh must keep the rollback")
        self.publish(revoked=[("macos.textutil", 1)])
        self.update()
        actions = self.library.select(HOST)[0]["actions"]
        self.assertEqual("blocked", actions[ACTION["id"]][0]["status"])
        (self.source / "macos/index.json").write_bytes(old)
        (self.source / "macos/index.json.sig").write_bytes(old_sig)
        with self.assertRaisesRegex(schema.CardError, "older"):
            self.update()

    def test_unsigned_import_cannot_block_or_replace_catalog_card(self):
        self.library.add(package.build(CARD))
        self.publish(CARD)
        self.update()
        self.assertTrue(next(self.library.cards("macos"))["trusted"])
        with self.assertRaisesRegex(schema.CardError, "different content"):
            self.library.add(package.build(CARD))

    def test_publish_requires_native_evidence(self):
        for receipts in ([], [receipt("simulated")]):
            with self.assertRaisesRegex(schema.CardError, "evidence"):
                catalog.publish(self.source, "macos", [package.build(CARD, receipts)], self.key)

    def test_tampered_index_is_refused(self):
        self.publish(CARD)
        path = self.source / "macos/index.json"
        path.write_bytes(path.read_bytes().replace(b'"sequence":1', b'"sequence":9'))
        with self.assertRaisesRegex(schema.CardError, "signature"):
            self.update()
        self.assertEqual([], list(self.library.cards("macos")))


class InventoryTests(unittest.TestCase):
    def test_coverage_marks_open_functions_and_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "demo.desktop"
            entry.write_text("[Desktop Entry]\nName=Demo\n[Desktop Action n]\nName=New Window\n")
            app, parts, _ = discover.discover(entry)
        book = {"sources": [{"kind": "handbook", "name": "Demo manual"}],
                "functions": [{"id": "export", "title": "Export", "sources": ["Demo manual"]}]}
        result = inventory.merge(app, parts, book)
        report = inventory.coverage(result)
        self.assertEqual((2, 2, [], True), (report["total"], report["open"], report["verified"],
                                            report["handbook_read"]))
        newer = {**result, "app": {**app, "build": "2"}}
        self.assertEqual(2, len(inventory.diff(result, newer)["recheck"]))


if __name__ == "__main__":
    unittest.main()
