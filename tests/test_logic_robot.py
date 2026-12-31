import copy
import json
import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from appatlas import (logic_adapter, logic_live, logic_project, logic_robot as bot,
                      logic_trial, logic_write, package, schema)
from scripts.logic_check import fixtures

ROOT = Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT / "cards/drafts/logic-live/card.json").read_bytes())
PIANO = ROOT / "cards/synths/logic/studio_piano.json"


class LogicRobotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()

    def test_build(self):
        report = bot.build(ROOT, self.folder / "result")
        out = Path(report["out"])
        self.assertEqual(report["cards"]["live"]["needs_trial"],
                         ["export_track", "bounce_project", "bounce_track"])
        for path in (out / "packages").glob("*.kbcard"):
            self.assertEqual(path.read_bytes(), (ROOT / "dist/macos" / path.name).read_bytes())
        self.assertEqual(len(json.loads((out / "packages/search/index.json").read_bytes())
                             ["entries"]), 2)
        cards = [schema.validate(json.loads(p.read_bytes()))
                 for p in (out / "instrument-drafts").glob("*.json")]
        self.assertEqual(len(cards), report["profiles"])
        self.assertGreater(len(cards), 30)
        self.assertEqual(sum(len(c["actions"]) - 1 for c in cards), report["numeric_candidates"])
        for card in cards:
            self.assertTrue(all(a["params"]["plugin"]["type"] == "choice" for a in card["actions"]))
            package.load(package.build(card))

    def test_reject_drift(self):
        card = copy.deepcopy(BASE)
        card["actions"][0]["routes"][0]["params"] = {}
        with self.assertRaises(schema.CardError):
            bot.compile_card(card, logic_adapter)
        with patch.object(logic_adapter, "fingerprint", return_value="0" * 64):
            report = bot.build(ROOT, self.folder / "other")
        self.assertEqual(report["cards"]["live"]["historical_matches"], 0)
        self.assertEqual(report["instrument_drafts"], 0)

    def test_lifecycles(self):
        for action in BASE["actions"]:
            names = bot.scenario(BASE, [action["id"]])
            self.assertIn(action["id"], names)
            self.assertEqual(len(names), len(set(names)))
        self.assertEqual(bot.scenario(BASE, ["move_region"]),
                         ["split_region", "move_region", "delete_region"])
        self.assertEqual(bot.scenario(BASE, ["load_preset"]),
                         ["replace_effect", "open_effect_window", "presets", "load_preset",
                          "move_effect"])
        self.assertEqual(bot.scenario(BASE, ["set_automation_value"]),
                         ["add_track", "rename_track", "create_automation", "set_automation_value",
                          "clear_automation", "delete_track"])
        with self.assertRaises(schema.CardError):
            bot.scenario({**BASE, "actions": BASE["actions"][10:]}, ["rename_track"])

    def test_identity(self):
        original, _, _ = fixtures(self.folder)
        probe = bot.fixture(original, self.folder)
        self.assertNotEqual(probe.stat().st_ino, original.stat().st_ino)
        with patch.object(bot, "windows_clear", return_value=True), patch.object(
                logic_live, "logic"), patch.object(
                logic_live, "project_window", return_value=(probe.name, object())), patch.object(
                logic_project, "_path", return_value=original) as path, patch.object(
                logic_live, "transport", return_value={"playing": False, "recording": False,
                                                      "dialogs": []}) as state:
            with self.assertRaises(schema.CardError):
                bot.check_fixture(probe)
            path.return_value = probe
            self.assertEqual(bot.check_fixture(probe), probe.name)
            state.return_value["recording"] = True
            with self.assertRaises(schema.CardError):
                bot.check_fixture(probe)
            self.assertRaises(schema.CardError, bot.check_fixture, original)
        (original / "link").symlink_to(probe)
        self.assertRaises(schema.CardError, bot.fixture, original, self.folder)

    def test_local_help_does_not_merge_similar_controls(self):
        for lang in ("de", "en"):
            p = self.folder / "Contents/Resources" / (lang + ".lproj")
            p.mkdir(parents=True)
            (p / "QuickHelp.plist").write_bytes(plistlib.dumps({
                k: {"_LOCALIZABLE_": {"Title": lang, "Text": "ignored"}} for k in ("a", "b")}))
        result = bot.quick_help(self.folder)
        self.assertEqual(len({f["id"] for f in result["functions"]}), 2)
        self.assertNotIn("ignored", str(result))
        self.assertEqual(result["functions"][0]["titles"], {"de": "de", "en": "en"})

    def test_wrong_range_or_identity(self):
        profile = json.loads(PIANO.read_bytes())
        here = {"window": "Probe", "plugin": "Studio Piano",
                "parameters": copy.deepcopy(profile["parameters"])}
        for key, raw in (("instrument", 1), ("main_volume", 67), ("main_volume", True)):
            self.assertRaises(schema.CardError, bot.bind, profile, BASE, here, key, raw)
        here["parameters"][1]["section"] = "other"
        self.assertRaises(schema.CardError, bot.bind, profile, BASE, here, "main_volume", 60)


class InstrumentTrial(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(PIANO.read_bytes())
        self.rows = copy.deepcopy(self.profile["parameters"])
        self.writes = []
        self.failure = False
        for key in ("parameter", "parameters"):
            mock = patch.object(logic_write, key, getattr(self, key))
            mock.start()
            self.addCleanup(mock.stop)

    def parameters(self, window, plugin):
        if window != "Probe":
            raise logic_live.LogicError("plugin_window_not_open")
        return {"window": window, "plugin": plugin, "parameters": copy.deepcopy(self.rows)}

    def parameter(self, window, plugin, key, raw, apply):
        self.parameters(window, plugin)
        row = next(r for r in self.rows if r["id"] == key)
        before = row["raw"]
        if apply:
            self.writes.append(raw)
            row["raw"] = raw
            if self.failure:
                raise logic_live.LogicError("lost_response")
        return {"before": {"raw": before}, "reached": True}

    def test_learn_unseen_controls(self):
        profile = bot.captured_profile(self.parameters("Probe", "New Synth"))
        self.assertNotIn("raw", profile["parameters"][1])
        self.assertNotIn("Probe", str(profile))
        self.assertNotIn("range", bot.instrument(profile, BASE)["controls"][1])
        card = bot.synth_card(bot.instrument(profile, BASE, trials=["main_volume"]), BASE)
        self.assertEqual(len(card["actions"]), 2)
        logic_trial.exercise(profile, BASE, card, "Probe", ["main_volume"], lambda: None)
        self.assertEqual(self.writes, [61, 60])

    def test_lost_reply_is_final(self):
        self.failure = True
        card = bot.synth_card(bot.instrument(self.profile, BASE), BASE)
        with self.assertRaises(logic_adapter.Uncertain):
            logic_trial.exercise(self.profile, BASE, card, "Probe",
                                 ["main_volume", "pedal_noise"], lambda: None)
        self.assertEqual(self.writes, [61])

    def test_isolated_trial_with_simulated_ax(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            project = bot.fixture(fixtures(root)[0], root)
            app = {"version": "12.2", "id": bot.APP, "build": "6644"}
            host = {"platform": "macos", "arch": "x86_64", "locale": "de", "os": "test"}
            with patch.object(bot, "check_fixture", return_value=project.name), patch.object(
                    logic_live, "mixer", return_value={"strips": [{"name": "Probe"}]}), patch(
                    "appatlas.discover.host", return_value=host), patch(
                    "appatlas.discover.macos_app", return_value=[app]):
                args = (ROOT, project, "Probe", PIANO, ["main_volume"], root / "trial")
                result = logic_trial.trial(*args)
                self.assertEqual(result["tested_once"], ["parameters", "set.main_volume"])
                entry = next((root / "trial/search").glob("macos.*.json"))
                self.assertIn("Studio Piano", json.loads(entry.read_bytes())["actions"][1]["title"]["de"])
                self.assertEqual(self.writes, [61, 60])
                self.assertEqual(self.rows, self.profile["parameters"])
                with self.assertRaises(FileExistsError):
                    logic_trial.trial(*args)

    def test_collateral_change_stops_without_another_write(self):
        def changed(*args):
            reply = self.parameter(*args)
            if args[-1]:
                self.rows[2]["raw"] = 0
            return reply
        with patch.object(logic_write, "parameter", changed):
            card = bot.synth_card(bot.instrument(self.profile, BASE), BASE)
            self.assertRaises(schema.CardError, logic_trial.exercise, self.profile, BASE, card,
                              "Probe", ["main_volume", "pedal_noise"], lambda: None)
        self.assertEqual(self.writes, [61])

    def test_missing_parameter_cannot_trigger_partial_trial(self):
        card = bot.synth_card(bot.instrument(self.profile, BASE), BASE)
        self.assertRaises(schema.CardError, logic_trial.exercise, self.profile, BASE, card,
                          "Probe", ["main_volume", "unknown"], lambda: None)
        self.assertFalse(self.writes)


class TrialWindows(unittest.TestCase):
    def test_only_real_editor_allowed(self):
        with patch("appatlas.logic_render._is_plugin_window", return_value=True) as plugin, \
                patch.object(logic_live, "kids", return_value=[]) as children, \
                patch.object(logic_live, "attr", side_effect=lambda w, k: {
                    "AXWindows": ["project", "instrument"], "AXRole": "AXSheet",
                    "AXSubrole": "AXStandardWindow" if w == "project" else "AXDialog"}[k]):
            self.assertTrue(bot.windows_clear("app"))
            plugin.return_value = False
            self.assertFalse(bot.windows_clear("app"))
            plugin.return_value = True
            children.return_value = ["sheet"]
            self.assertFalse(bot.windows_clear("app"))

    def test_lost_key_falls_back_to_the_menu_only_when_it_can_be_checked(self):
        from appatlas import logic_automation, logic_tracks

        with patch.object(logic_tracks, "_shortcut", return_value=(1, 0x100000)), \
                patch.object(logic_tracks, "_in_front"), patch("time.sleep"), \
                patch.object(logic_automation, "_key") as key, \
                patch.object(logic_tracks, "kids", return_value=[]), \
                patch.object(logic_tracks, "attr", return_value=None):
            logic_tracks._menu("app", ("Ablage", "Sichern"), lambda: True)
            logic_tracks._menu("app", ("Spur", "Neu"))  # unchecked: never repeated
            with self.assertRaisesRegex(logic_tracks.NothingWritten, "menu_entry"):
                logic_tracks._menu("app", ("Ablage", "Sichern"), lambda: False)
            self.assertEqual(key.call_count, 3)

    def test_channel_name_ignores_the_placeholder_label(self):
        data = {"out": {"AXDescription": "80 27 4"}, "bare": {"AXDescription": "Master"},
                "field": {"AXDescription": "Name", "AXRole": "AXTextField", "AXValue": "Output"}}
        with patch.object(logic_live, "kids", side_effect=lambda e: {"out": ["field"]}.get(e, [])), \
                patch.object(logic_live, "attr", side_effect=lambda e, k: data[e].get(k)):
            self.assertEqual(logic_live.strip_name("out"), "Output")
            self.assertEqual(logic_live.strip_name("bare"), "Master")

    def test_undrawn_channel_is_read_from_the_inspector_or_flagged(self):
        labels = {"far": "80 27 4", "near": "Output", "ok": "Master"}
        names = {"far": "Output", "near": "Output", "ok": "Master"}
        read = {"far": {"name": "Output"}, "near": {"name": "Output", "automation": "Read"},
                "ok": {"name": "Master"}}
        with patch.object(logic_live, "label", side_effect=labels.get), \
                patch.object(logic_live, "strip_name", side_effect=names.get), \
                patch.object(logic_live, "_strip", side_effect=read.get):
            self.assertEqual(logic_live._drawn("ok", ["near"]), read["ok"])
            self.assertEqual(logic_live._drawn("far", ["near"]), read["near"])
            self.assertTrue(logic_live._drawn("far", [])["not_drawn"])

    def test_split_finds_the_part_logic_numbered(self):
        from appatlas.logic_timeline import _split_off

        entry = {"track": 4, "name": "T", "region": "Ton", "start": "1 Takt", "end": "87 Takte"}
        head, tail = {**entry, "end": "33 Takte"}, {**entry, "start": "33 Takte"}
        for name in ("Ton", "Ton.1"):
            part = {**tail, "region": name}
            self.assertEqual(_split_off([entry], [head, part], entry, 33), part)
        for wrong in ({**tail, "region": "Bass"}, {**tail, "track": 5}, {**tail, "end": "80 Takte"}):
            self.assertIsNone(_split_off([entry], [head, wrong], entry, 33))
        self.assertIsNone(_split_off([entry], [entry], entry, 33))

    def test_export_without_midi_closes_only_that_notice(self):
        from appatlas import logic_render

        for texts, expected in (([logic_render.NO_MIDI], True), (["Export läuft"], False)):
            with patch("time.sleep"), patch.object(logic_render, "_windows", return_value=["w"]), \
                    patch.object(logic_render, "_describe", return_value={"texts": texts}), \
                    patch.object(logic_render, "_buttons", return_value={"Abbrechen": "b"}), \
                    patch.object(logic_render, "_press") as press:
                self.assertIs(logic_render._nothing_to_export("app"), expected)
                self.assertEqual(press.called, expected)

    def test_key_command_is_read_from_the_menu(self):
        from appatlas import logic_tracks

        tree = {"bar": ["file"], "file": ["m1"], "m1": ["save", "export", "drop", "plain"]}
        data = {"file": {"AXTitle": "Ablage"},
                "save": {"AXTitle": "Sichern", "AXMenuItemCmdChar": "S",
                         "AXMenuItemCmdModifiers": 0.0},
                "export": {"AXTitle": "Bounce", "AXMenuItemCmdChar": "B",
                           "AXMenuItemCmdModifiers": 4.0},
                "drop": {"AXTitle": "Löschen", "AXMenuItemCmdChar": "",
                         "AXMenuItemCmdModifiers": 0.0},
                "plain": {"AXTitle": "Editor", "AXMenuItemCmdChar": "E",
                          "AXMenuItemCmdModifiers": 8.0}}
        with patch.object(logic_tracks, "kids", side_effect=lambda e: tree.get(e, [])), \
                patch.object(logic_tracks, "attr", side_effect=lambda e, k: (
                    "bar" if k == "AXMenuBar" else data.get(e, {}).get(k))):
            def keys(name):
                return logic_tracks._shortcut("app", ("Ablage", name))
            self.assertEqual(keys("Sichern"), (1, 0x100000))
            self.assertEqual(keys("Bounce"), (11, 0x140000))
            for name in ("Löschen", "Editor", "Fehlt"):
                self.assertIsNone(keys(name))

    def test_renamed_export_is_followed(self):
        """Logic 12.2 finished a track export as "Atlas Ton_1.wav"."""
        from appatlas import logic_render

        seen = [set(), {"a.wav"}, {"a.wav"}, {"a.wav", "a_1.wav"}] + [{"a_1.wav"}] * 9
        with patch("time.sleep"):
            self.assertEqual(logic_render._settled(iter(seen).__next__), ["a_1.wav"])
            self.assertEqual(logic_render._settled(set, 5), [])

    def test_dropped_or_empty_export_ends_the_wait(self):
        """Logic 12.2 left a WAV without audio and moved it to the Trash after 4 s."""
        import wave

        from appatlas import logic_render

        def write(path, frames):
            with wave.open(str(path), "wb") as stream:
                stream.setparams((1, 2, 48000, 0, "NONE", "none"))
                stream.writeframes(bytes(frames))

        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(logic_render, "_windows", return_value=[]), \
                patch("time.sleep") as sleep:
            target = Path(tmp) / "track.wav"
            write(target, 0)
            self.assertFalse(logic_render._audio_facts(target)["complete"])
            self.assertFalse(logic_render._wait_file("app", target))
            self.assertLess(sleep.call_count, 200)

            polls = []

            def drop(_):
                polls.append(1)
                if len(polls) == 8:
                    target.unlink()
            sleep.side_effect = drop
            self.assertFalse(logic_render._wait_file("app", target))
            self.assertLess(len(polls), 40)
            result = logic_render._result("app", target, False, logic_render._facts(target))
            self.assertFalse(result["reached"])
            self.assertTrue(result["file"]["missing"])

            def refill(_):  # a short gap and a late start are no failure
                polls.append(1)
                if len(polls) == 5:
                    target.unlink()
                if len(polls) == 15:
                    write(target, 96000)
            polls.clear()
            write(target, 0)
            sleep.side_effect = refill
            self.assertTrue(logic_render._wait_file("app", target))

    def test_no_truncated_audio_or_unexpected_folder(self):
        import wave

        from appatlas import logic_render
        from scripts.logic_live_check import audio_verified

        with tempfile.TemporaryDirectory() as tmp, patch("subprocess.run") as command:
            folder = Path(tmp).resolve()
            target = folder / "test.wav"
            with wave.open(str(target), "wb") as stream:
                stream.setparams((1, 2, 44100, 44100, "NONE", "none"))
                stream.writeframes(bytes(88200))
            value = {"target": str(target), "file": logic_render._audio_facts(target),
                     "bytes": target.stat().st_size, "dialogs": []}
            command.return_value.returncode = 0
            self.assertTrue(audio_verified(value, folder))
            self.assertFalse(audio_verified(value, folder.parent))
            target.write_bytes(target.read_bytes()[:512])
            value.update(file=logic_render._audio_facts(target), bytes=target.stat().st_size)
            self.assertFalse(audio_verified(value, folder))
            command.assert_called_once()
