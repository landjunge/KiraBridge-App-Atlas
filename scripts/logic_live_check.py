"""Native trials only on an explicitly opened disposable robot fixture.

python -B scripts/logic_live_check.py <absolute-fixture> <window> <plugin> <out> [a,b,c prior.json]

Prepare with appatlas robot logic --fixture TEST.logicx. Use a separate test session.
Open its mixer and prepare the indicated strip. Tests may play, edit, save and export.
An interrupted trial consumes the fixture. Never resume or retry an uncertain edit.
"""

import json
import platform
import signal
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from appatlas import (  # noqa: E402
    discover, execpath, logic_adapter, logic_automation, logic_effects, logic_live,
    logic_project, logic_render, logic_robot, logic_tracks, logic_write, package, robot, schema, status, verify)

DRAFT = ROOT / "cards/drafts/logic-live/card.json"
ABSENT = "Atlas-gibt-es-nicht"


def audio_verified(value, directory):
    """Use a second reader on a complete nonempty export inside the disposable folder."""
    import subprocess
    target = Path(value["target"])
    if (target.is_symlink() or target.resolve().parent != directory.resolve()
            or target.suffix.lower() != ".wav" or value["dialogs"]
            or value["file"].get("seconds", 0) <= 0 or not value["file"].get("complete")
            or target.stat().st_size != value["bytes"]):
        return False
    return subprocess.run(["/usr/bin/afinfo", str(target)], capture_output=True,
                          timeout=30).returncode == 0


def state(project):
    """Everything a run must leave as it was."""
    reply = run_operation("mixer", {"project": project})
    return reply["value"]["strips"]


def unselected(tracks):
    return [{k: v for k, v in t.items() if k != "focused"} for t in tracks]


class TooLong(Exception):
    pass


def _alarm(*_):
    raise TooLong("native trial deadline or explicit worker stop")


def run_operation(operation, values):
    route = {"adapter": logic_adapter.ADAPTER, "operation": operation,
             "params": {name: "{%s}" % name for name in logic_adapter.OPERATIONS[operation][1]}}
    reply = logic_adapter.run(route, values)
    if not reply["accepted"]:  # refusals of the negative cases show up here too
        print("  reply", operation, reply["error"], flush=True)
    return reply


def untouched(card, old, attempted, host, adapter):
    """A failed or uncertain attempt must never fall back to a previous success."""
    target = {**host, "adapters": {logic_adapter.ADAPTER: adapter}}
    keep = []
    for action in card["actions"]:
        if action["id"] in attempted:
            continue
        route = action["routes"][0]
        matched = status.matching(card, action, route, old, target)
        if matched:
            keep.append(matched[0])
    return keep


def main(project, window, plugin, out, only="", prior=""):
    card = logic_robot.compile_card(json.loads(DRAFT.read_bytes()), logic_adapter)
    wanted = {a for a in only.split(",") if a}
    schema.need(not only or wanted and wanted <= {a["id"] for a in card["actions"]},
                "unknown Logic action")
    previous = json.loads(Path(prior).read_text("utf-8"))["receipts"] if prior else []
    needed = set(logic_robot.scenario(card, wanted))
    host = discover.host()
    app = discover.macos_app("/Applications/Logic Pro.app")[0]
    host.update(version=app["version"], build=app["build"])
    host["app_id"] = app["id"]
    schema.need(status.compatibility(card, host) == "ok", "unsupported Logic build")
    path = Path(project)
    project = logic_robot.check_fixture(path)
    schema.need(not Path(out).resolve().is_relative_to(path), "output inside fixture")
    out = robot.fresh_output(out)
    schema.need(sum(s["name"] == window for s in state(project)) == 1, "ambiguous strip")
    (path.parent / "attempted").touch(exist_ok=False)
    schema.need(run_operation("set_playhead", {"project": project, "bar": 1, "beat": 1})
                ["accepted"], "initial position not reached")
    before = state(project)
    names = [s["name"] for s in before]
    number = names.index(window) + 1
    strip = before[number - 1]
    target = {"project": project, "strip": number, "name": window}
    parameter = None
    if needed.intersection(("parameters", "set_parameter")):
        logic_write.close_windows()
        schema.need(run_operation("open_window", target)["accepted"], "plug-in not open")
        if "set_parameter" in needed:
            rows = run_operation("parameters", {"window": window, "plugin": plugin})
            parameter = next(p for p in rows["value"]["parameters"]
                             if p["type"] == "number" and p["enabled"]
                             and p["raw_max"] - p["raw_min"] > 20 and p["raw"] is not None
                             and int(p["raw"]) == p["raw"])
            old = int(parameter["raw"])
            new = old + 10 if old + 10 <= parameter["raw_max"] else old - 10
    receipts, done = [], []

    def parameter_values(raw, ident=None):
        return {"window": window, "plugin": plugin, "parameter": ident or parameter["id"], "raw": raw}

    def current_raw():
        rows = run_operation("parameters", {"window": window, "plugin": plugin})["value"]
        return next(p for p in rows["parameters"] if p["id"] == parameter["id"])["raw"]

    def others():
        return [s for i, s in enumerate(state(project)) if i != number - 1]

    def listed():
        return [t["name"] for t in run_operation("tracks", {"project": project})["value"]["tracks"]]

    tracks_before, test = listed(), {}

    def on_test(name, **extra):
        return run_operation(name, {"project": project, "track": test["track"],
                                    "name": test["name"], **extra})

    def points():
        return on_test("automation_points")["value"]["points"]

    def refused_for(name, **extra):
        return run_operation(name, {"project": project, "track": test["track"],
                                    "name": ABSENT, **extra})

    def track_check(name):
        if name == "add_track":
            reply = run_operation(name, {"project": project})
            test.update(track=reply["value"]["track"]["number"],
                        name=reply["value"]["track"]["name"])
            good = bool(reply["accepted"] and len(listed()) == len(tracks_before) + 1)
            refused = run_operation(name, {"project": ABSENT})
        elif name == "rename_track":
            reply = on_test(name, new_name="Atlas-Test")
            refused = refused_for(name, new_name="x")
            good = bool(reply["accepted"] and listed()[test["track"] - 1] == "Atlas-Test")
            test["name"] = listed()[test["track"] - 1]
        elif name == "create_automation":
            empty = points() == []
            reply = on_test(name)
            good = bool(empty and reply["accepted"] and len(points()) >= 2)
            refused = refused_for(name)
        elif name == "automation_points":
            reply = on_test(name)
            refused = refused_for(name)
            good = bool(reply["accepted"] and reply["value"]["points"])
        elif name in ("set_automation_value", "move_automation_point"):
            first = next(p for p in points() if p["parameter"] == 7)
            at = {"parameter": 7, "position": first["position"]}
            if name == "set_automation_value":
                reply = on_test(name, **at, value=60)
                good = any(p["position"] == first["position"] and p["value"] == 60
                           for p in points())
                refused = on_test(name, parameter=7, position="999 1 1 1", value=60)
            else:
                reply = on_test(name, **at, to="3 2 1 1")
                good = any(p["parameter"] == 7 and p["position"] == "3 2 1 1" for p in points())
                refused = on_test(name, parameter=7, position="999 1 1 1", to="4 1 1 1")
            good = bool(reply["accepted"] and good)
        elif name == "clear_automation":
            refused = refused_for(name)
            reply = on_test(name)
            good = bool(reply["accepted"] and points() == [])
        else:  # delete_track
            refused = refused_for(name)
            reply = on_test(name)
            good = bool(reply["accepted"] and listed() == tracks_before)
        # The test track is new; every other channel must be as before.
        others_now = [s for s in state(project) if s["name"] in names]
        return good, not refused["accepted"], others_now == before, reply["metrics"]["ms"]

    def document():
        return Path(logic_project.current(project)["path"])

    def project_check(name):
        if name == "open_window":
            values = {"project": project, "strip": number, "name": window}
            logic_write.close_windows()
            reply = run_operation(name, values)
            good = bool(reply["accepted"] and reply["value"]["controls_view"])
            refused = run_operation(name, {**values, "name": ABSENT})
        elif name == "save_project":
            reply = run_operation(name, {"project": project})
            good = reply["accepted"]
            refused = run_operation(name, {"project": ABSENT})
        elif name == "save_project_as":
            original = document()
            copy = original.parent / f"Atlas-Abnahme-{int(time.time())}.logicx"
            stamp = logic_project._stamp(original)
            reply = run_operation(name, {"project": project, "new_name": copy.stem})
            good = bool(reply["accepted"] and copy.is_dir()
                        and logic_project._stamp(original) == stamp)
            refused = run_operation(name, {"project": copy.name, "new_name": copy.stem})
            test["copy"] = copy
        elif name == "close_project":
            refused = run_operation(name, {"project": ABSENT})
            reply = run_operation(name, {"project": test["copy"].name})
            good = reply["accepted"]
        else:  # open_project
            refused = run_operation(name, {"path": str(test["copy"].parent / ABSENT)})
            reply = run_operation(name, {"path": str(test["copy"])})
            time.sleep(30)
            same = run_operation("mixer", {"project": test["copy"].name})["value"]["strips"]
            good = bool(reply["accepted"] and same == before)
        if name in ("open_window", "save_project"):
            unchanged = state(project) == before
        else:
            unchanged = True  # compared as a whole after reopening
        return good, not refused["accepted"], unchanged, reply["metrics"]["ms"]

    SENDS = ("add_send", "set_send_level", "set_send_mode", "set_send_bypass", "remove_send",
             "set_output", "set_input")
    routing = {}

    def strips_named(name):
        return [(i + 1, s) for i, s in enumerate(state(project)) if s["name"] == name]

    def mine():
        return state(project)[number - 1]

    def routing_check(name):
        """Buses nothing uses yet carry the test send and output; other channels stay."""
        if not routing:
            used = {v for s in state(project) for v in
                    [s.get("input"), s.get("output")] + [x["bus"] for x in s["sends"]]}
            routing["free"] = [f"Bus {n}" for n in range(32, 0, -1) if f"Bus {n}" not in used]
        SEND, OUT, IN, OTHER = routing["free"][:4]
        def rest():
            return [s for s in state(project) if s["name"] in names and s["name"] != window]

        others_before = [s for s in before if s["name"] != window]
        send = {**target, "slot": len(strip["sends"]) + 1, "bus": SEND}
        wrong = {**send, "bus": IN}
        if name == "add_send":
            channels = [s["name"] for s in state(project)]
            reply = run_operation(name, {**target, "bus": SEND})
            routing["aux"] = [s["name"] for s in state(project) if s["name"] not in channels]
            print("  add_send value", reply["value"], "new", routing["aux"], flush=True)
            good = ([s["bus"] for s in mine()["sends"]][len(strip["sends"]):] == [SEND]
                    and len((reply["value"] or {}).get("receivers", [])) == 1)
            refused = run_operation(name, {**target, "name": ABSENT, "bus": SEND})
        elif name == "set_send_level":
            reply = run_operation(name, {**send, "level_db": "-12"})
            good = mine()["sends"][-1]["level_db"] == -12
            refused = run_operation(name, {**wrong, "level_db": "-6"})
            good = good and mine()["sends"][-1]["level_db"] == -12
        elif name == "set_send_mode":
            reply = run_operation(name, {**send, "mode": "pre_fader"})
            good = reply["value"]["after"] == ["pre_fader"]
            refused = run_operation(name, {**wrong, "mode": "post_pan"})
            good = good and run_operation(name, {**send, "mode": "post_pan"})["accepted"]
        elif name == "set_send_bypass":
            reply = run_operation(name, {**send, "bypassed": True})
            good = mine()["sends"][-1]["bypassed"] is True
            refused = run_operation(name, {**wrong, "bypassed": False})
            run_operation(name, {**send, "bypassed": False})
            good = good and mine()["sends"][-1]["bypassed"] is False
        elif name == "remove_send":
            refused = run_operation(name, wrong)
            reply = run_operation(name, send)
            good = mine() == strip
        elif name == "set_output":
            old = strip["output"]
            reply = run_operation(name, {**target, "output": OUT})
            good = mine()["output"] == OUT
            refused = run_operation(name, {**target, "output": "Bus 999"})
            run_operation(name, {**target, "output": old})
            good = good and mine() == strip
        else:  # set_input, on the aux that add_send created
            aux = routing["aux"][0]
            index = strips_named(aux)[0][0]
            values = {"project": project, "strip": index, "name": aux}
            reply = run_operation(name, {**values, "source": IN})
            good = strips_named(aux)[0][1]["input"] == IN
            if not good:
                print("  input", strips_named(aux)[0][1]["input"], reply["value"], flush=True)
            refused = run_operation(name, {**values, "name": ABSENT, "source": OTHER})
            run_operation(name, {**values, "source": SEND})
            good = good and strips_named(aux)[0][1]["input"] == SEND
        kept = {k: v for k, v in mine().items() if k not in ("sends", "output")}
        unchanged = rest() == others_before and kept == {
            k: v for k, v in strip.items() if k not in ("sends", "output")}
        return bool(reply["accepted"] and good), not refused["accepted"], unchanged, \
            reply["metrics"]["ms"]

    FX = ("insert_effect_at", "replace_effect", "open_effect_window", "presets", "load_preset",
          "move_effect")
    fx = {}

    def chain():
        return [i["plugin"] for i in mine()["inserts"]]

    def effects_check(name):
        """An extra Echo is appended, moved and removed again; the rest of the chain stays."""
        if not fx:
            fx["start"] = mine()["inserts"]
            fx["others"] = [s for s in state(project) if s["name"] != window]
        plain = [i["plugin"] for i in fx["start"]]
        last = len(plain) + 1
        at = {**target, "slot": last, "plugin": "Echo"}
        wrong = {**at, "plugin": ABSENT}
        head = {"window": window, "plugin": "Echo"}
        if name == "insert_effect_at":
            reply = run_operation(name, {**target, "path": "Delay/Tape Delay", "position": 2})
            good = chain() == plain[:1] + ["Tape Delay"] + plain[1:]
            refused = run_operation(name, {**target, "path": "Delay/Tape Delay", "position": 15})
            run_operation("remove_effect", {**target, "slot": 2, "plugin": "Tape Delay"})
            good = good and chain() == plain
        elif name == "replace_effect":
            run_operation("insert_effect", {**target, "path": "Delay/Tape Delay"})
            mine_slot = {**target, "slot": last, "plugin": "Tape Delay"}
            refused = run_operation(name, {**mine_slot, "plugin": ABSENT, "path": "Delay/Echo"})
            reply = run_operation(name, {**mine_slot, "path": "Delay/Echo"})
            good = chain() == plain + ["Echo"]
        elif name == "open_effect_window":
            refused = run_operation(name, wrong)
            reply = run_operation(name, at)
            good = bool(reply["value"] and reply["value"]["controls_view"])
        elif name == "presets":
            reply = run_operation(name, head)
            fx["presets"] = reply["value"]["presets"]
            good = len(fx["presets"]) > 1
            refused = run_operation(name, {**head, "plugin": ABSENT})
        elif name == "load_preset":
            reply = run_operation(name, {**head, "preset": fx["presets"][-1]})
            good = reply["value"]["after"] == fx["presets"][-1].split("/")[-1]
            refused = run_operation(name, {**head, "preset": ABSENT})
        else:  # move_effect, with an automation point that has to travel along
            logic_write.close_windows()
            refused = run_operation(name, {**wrong, "to": 1})
            automate(last, "Echo")
            reply = run_operation(name, {**at, "to": 1})
            carried = reply["value"].get("automation") or {}
            good = chain() == ["Echo"] + plain and carried.get("kept") is True \
                and carried.get("handed_over", 0) >= 1
            print("  automation", carried, flush=True)
            back = run_operation(name, {**target, "slot": 1, "plugin": "Echo", "to": last})
            good = good and back["accepted"] and chain() == plain + ["Echo"]
            run_operation("remove_effect", at)
            good = good and mine()["inserts"] == fx["start"]
        kept = [i for i in mine()["inserts"] if i["plugin"] != "Echo"]
        unchanged = ([(i["plugin"], i["bypassed"]) for i in kept]
                     == [(i["plugin"], i["bypassed"]) for i in fx["start"]]
                     and [s for s in state(project) if s["name"] != window] == fx["others"])
        return bool(reply["accepted"] and good), not refused["accepted"], unchanged, \
            reply["metrics"]["ms"]

    RENDER = ("dialogs", "answer_dialog", "export_midi", "export_track", "bounce_project",
              "bounce_track")
    rd = {}

    def render_check(name):
        """Every export leaves a new file or track; a second call on it is refused."""
        here = {"project": project}
        stamp = rd.setdefault("stamp", "%d" % time.time())
        rd.setdefault("strips", placed())
        rd.setdefault("tracks", read("tracks")["tracks"])
        # an audible track: Logic bounces nothing from a muted one
        if name in ("export_track", "bounce_track"):
            heard = next(t for t in rd["tracks"] if t["name"] == window and t["mute"] is False)
            one = {**here, "track": heard["number"], "name": heard["name"]}
        if name == "dialogs":
            reply = run_operation(name, {})
            try:  # the operation takes nothing: a route that passes a value is no route
                logic_adapter.run({"adapter": logic_adapter.ADAPTER, "operation": name,
                                   "params": {"title": "{title}"}}, {"title": ABSENT})
                refused = {"accepted": True}
            except logic_adapter.Blocked:
                refused = {"accepted": False}
            good = reply["value"] == {"dialogs": []}
        elif name == "answer_dialog":
            logic_render._front(logic_live.logic(), project)
            logic_tracks._menu(logic_live.logic(), logic_render.MIX)
            time.sleep(3)
            title = run_operation("dialogs", {})["value"]["dialogs"][0]["title"]
            refused = run_operation(name, {"title": title, "button": ABSENT})
            reply = run_operation(name, {"title": title, "button": "Abbrechen"})
            good = run_operation("dialogs", {})["value"] == {"dialogs": []}
        elif name in ("export_midi", "bounce_project"):
            args = {**here, "file_name": "Atlas-%s-%s" % (name, stamp)}
            if name == "bounce_project":
                args["end_bar"] = 3
            reply = run_operation(name, args)
            good = bool(reply["accepted"] and reply["value"]["reached"])
            schema.need(good, "export uncertain")
            # Exercise only the preview on an existing target. Never repeat an export.
            try:
                logic_adapter.OPERATIONS[name][2](args, False)
            except logic_write.NothingWritten as exc:
                refused = {"accepted": str(exc) != "target_exists"}
            else:
                refused = {"accepted": True}
        elif name == "export_track":
            refused = run_operation(name, {**one, "name": ABSENT})
            schema.need(not refused["accepted"], "negative export failed")
            reply = run_operation(name, one)
            good = bool(reply["accepted"] and reply["value"]["reached"])
        else:  # bounce_track
            args = {**one, "new_name": "Atlas-BiP-%s" % stamp}
            refused = run_operation(name, {**args, "new_name": heard["name"]})
            schema.need(not refused["accepted"], "negative bounce failed")
            reply = run_operation(name, args)
            good = bool(reply["accepted"] and reply["value"]["reached"]
                        and [t["name"] for t in read("tracks")["tracks"]].count(args["new_name"]) == 1)
            if good:
                # A second undo could remove an unrelated edit. Require the exact baseline.
                undo()
                # The selection moves to the bounced track; everything else must be as before.
                good = unselected(read("tracks")["tracks"]) == unselected(rd["tracks"])
        if name in ("export_track", "bounce_project"):
            schema.need(good, "uncertain audio export")
            good = audio_verified(reply["value"], document().parent)
            schema.need(good, "audio verification failed")
        unchanged = placed() == rd["strips"]
        return bool(reply["accepted"] and good), not refused["accepted"], unchanged, \
            reply["metrics"]["ms"]

    def automate(slot, plugin):
        """Logic's own command: one point for the parameter just touched."""
        app = logic_live.logic()
        number = strips_named(window)[0][0]
        with logic_automation.AutoSelect(app, project, number, window) as lanes:
            logic_effects._channel(app, project, number, window, slot, plugin, lanes)
            logic_tracks._focus(app, project, number, window)
            logic_tracks._menu(app, ("Mix", "Spurautomation erstellen",
                                     "1 Automationspunkt für sichtbaren Parameter erstellen"))
            time.sleep(1.5)

    TL = ("regions", "split_region", "move_region", "delete_region", "markers", "create_marker",
          "delete_marker", "set_playhead", "set_cycle", "set_playback")
    tl = {}

    def read(name):
        return run_operation(name, {"project": project})["value"]

    def region_list():
        return [{k: v for k, v in r.items() if k != "selected"}
                for r in read("regions")["regions"]]

    def timeline_check(name):
        """One long region is split, moved, deleted and brought back with Logic's undo."""
        if not tl:
            tl["strips"] = placed()
        if name in ("create_marker", "delete_marker") and "markers" not in tl:
            tl["markers"] = read("markers")["markers"]
        if name in ("split_region", "move_region", "delete_region") and "target" not in tl:
            tl["regions"] = region_list()
            tl["target"] = next(r for r in tl["regions"] if r["start"] == "1 Takt"
                                and int(r["end"].split()[0]) > 64)
        if "target" in tl:
            one = {k: tl["target"][k] for k in ("track", "name", "region", "start")}
            one["project"] = project
        here = {"project": project}
        absent = {"project": ABSENT}

        def parts():
            return [r for r in region_list() if r["track"] == one["track"]]

        if name in ("regions", "markers"):
            reply = run_operation(name, here)
            refused = run_operation(name, absent)
            good = bool(reply["value"] and reply["value"][name])
        elif name == "split_region":
            refused = run_operation(name, {**one, "bar": 2000})
            reply = run_operation(name, {**one, "bar": 33})
            good = [p["start"] for p in parts()] == ["1 Takt", "33 Takte"]
            tl["part"] = parts()[-1]["region"]  # audio parts are numbered: "Name.1"
            good = good and reply["value"]["new_region"]["region"] == tl["part"]
        elif name == "move_region":
            second = {**one, "region": tl["part"], "start": "33 Takte"}
            refused = run_operation(name, {**second, "start": "34 Takte", "bar": 41})
            reply = run_operation(name, {**second, "bar": 41})
            good = [p["start"] for p in parts()] == ["1 Takt", "41 Takte"]
        elif name == "delete_region":
            moved = {**one, "region": tl["part"], "start": "41 Takte"}
            refused = run_operation(name, {**moved, "region": ABSENT})
            reply = run_operation(name, moved)
            good = [p["start"] for p in parts()] == ["1 Takt"]
            for _ in range(3):
                undo()
            good = good and region_list() == tl["regions"]
        elif name in ("create_marker", "delete_marker"):
            used = {m["bar"] for m in tl["markers"]}
            free = tl.setdefault("free", next(b for b in range(2, 200) if b not in used))
            if name == "create_marker":
                refused = run_operation(name, {**here, "bar": tl["markers"][0]["bar"]})
                reply = run_operation(name, {**here, "bar": free})
                good = len(read("markers")["markers"]) == len(tl["markers"]) + 1
            else:
                refused = run_operation(name, {**here, "bar": free + 200})
                reply = run_operation(name, {**here, "bar": free})
                good = read("markers")["markers"] == tl["markers"]
        elif name == "set_playhead":
            refused = run_operation(name, {**absent, "bar": 2, "beat": 1})
            reply = run_operation(name, {**here, "bar": 21, "beat": 3})
            now = read("transport")
            good = (now["bar"], now["beat"]) == (21, 3)
            run_operation(name, {**here, "bar": 1, "beat": 1})
        elif name == "set_cycle":
            old = bool(read("transport")["cycle"])
            refused = run_operation(name, {**absent, "on": not old})
            reply = run_operation(name, {**here, "on": not old})
            good = read("transport")["cycle"] is (not old)
            run_operation(name, {**here, "on": old})
            good = good and read("transport")["cycle"] is old
        else:  # set_playback, silent: the stereo output is muted for the run
            # Logic names the output channel after the template: "Stereo Out" or "Output".
            outs = strips_named("Stereo Out") + strips_named("Output")
            schema.need(len(outs) == 1, "ambiguous stereo output")
            index, output = outs[0][0], outs[0][1]["name"]
            master = {"project": project, "strip": index, "name": output, "control": "mute"}
            was = outs[0][1]["mute"]
            schema.need(type(was) is bool, "unknown output mute state")
            muted = run_operation("set_strip", {**master, "value": 1})
            schema.need(muted["accepted"] and strips_named(output)[0][1]["mute"] is True,
                        "output mute not confirmed")
            try:
                refused = run_operation(name, {**absent, "playing": True})
                run_operation("set_playhead", {**here, "bar": 1, "beat": 1})
                reply = run_operation(name, {**here, "playing": True})
                time.sleep(3)
                now = read("transport")
                good = now["playing"] is True and (now["bar"], now["beat"]) > (1, 1)
                stop = run_operation(name, {**here, "playing": False})
                good = good and stop["accepted"] and read("transport")["playing"] is False
            finally:  # unmute only once playback has really ended
                schema.need(not read("dialogs")["dialogs"], "inspect Logic dialog")
                if read("transport")["playing"] is False:
                    run_operation("set_strip", {**master, "value": int(bool(was))})
                else:
                    print("  still playing: the stereo output stays muted", flush=True)
        unchanged = placed() == tl["strips"]
        return bool(reply["accepted"] and good), not refused["accepted"], unchanged, \
            reply["metrics"]["ms"]

    def placed():
        """Faders follow the playhead, so channels are always compared at bar 1."""
        position = run_operation("set_playhead", {"project": project, "bar": 1, "beat": 1})
        schema.need(position["accepted"], "unknown playhead position")
        return state(project)

    def undo():
        app = logic_live.logic()
        menu = next(m for m in logic_live.kids(logic_live.attr(app, "AXMenuBar"))
                    if logic_live.attr(m, "AXTitle") == "Bearbeiten")
        logic_write._press(menu)
        time.sleep(0.8)
        item = next(i for i in logic_live.kids(logic_live.kids(menu)[0])
                    if (logic_live.attr(i, "AXTitle") or "").endswith("widerrufen"))
        logic_write._press(item)
        time.sleep(1.5)

    def check(name):
        """(positive passed, negative refused, neighbours unchanged and target restored, ms)"""
        if name in ("tracks", "mixer", "transport"):
            reply = run_operation(name, {"project": project})
            refused = run_operation(name, {"project": ABSENT})
            value = reply["value"] or {}
            if name == "tracks":
                shown = [t["name"] for t in value.get("tracks", [])]
                good = bool(shown) and shown == names[:len(shown)]
            elif name == "mixer":
                good = [s["name"] for s in value.get("strips", [])] == names
            else:
                good = value.get("playing") is False and isinstance(value.get("tempo"), float)
        elif name == "parameters":
            reply = run_operation(name, {"window": window, "plugin": plugin})
            refused = run_operation(name, {"window": ABSENT, "plugin": plugin})
            good = bool(reply["accepted"] and reply["value"]["parameters"])
        elif name == "set_parameter":
            reply = run_operation(name, parameter_values(new))
            good = bool(reply["accepted"] and current_raw() == new)
            refused = run_operation(name, parameter_values(new, ABSENT))
            run_operation(name, parameter_values(old))
            good = good and current_raw() == old
        elif name == "set_strip":
            good = True
            for control, value in (("volume", int(strip["volume_raw"]) - 20),
                                   ("pan", int(strip["pan_raw"]) + 10), ("mute", 1), ("solo", 1)):
                reply = run_operation(name, {**target, "control": control, "value": value})
                good = good and reply["accepted"]
                key = {"volume": "volume_raw", "pan": "pan_raw"}.get(control, control)
                good = good and state(project)[number - 1][key] == value
                run_operation(name, {**target, "control": control, "value": int(strip[key])})
            refused = run_operation(name, {**target, "name": ABSENT, "control": "mute", "value": 1})
        elif name in ("insert_effect", "remove_effect"):
            def chain():
                return [i["plugin"] for i in state(project)[number - 1]["inserts"]]
            start = chain()
            path = {**target, "path": "Delay/Tape Delay"}
            if name == "insert_effect":
                reply = run_operation(name, path)
                good = bool(reply["accepted"] and chain() == start + ["Tape Delay"])
                refused = run_operation(name, {**target, "path": "Delay/" + ABSENT})
                if chain() == start + ["Tape Delay"]:  # remove only what this run added
                    run_operation("remove_effect",
                                  {**target, "slot": len(start) + 1, "plugin": "Tape Delay"})
            else:
                run_operation("insert_effect", path)
                if chain() != start + ["Tape Delay"]:
                    return False, False, False, 0
                mine = {**target, "slot": len(start) + 1, "plugin": "Tape Delay"}
                refused = run_operation(name, {**mine, "plugin": ABSENT})
                reply = run_operation(name, mine)
                good = bool(reply["accepted"] and chain() == start)
        else:
            index = next(i for i, s in enumerate(before) if s["inserts"])
            slot = before[index]["inserts"][0]
            values = {"project": project, "strip": index + 1, "name": before[index]["name"],
                      "slot": slot["slot"], "plugin": slot["plugin"]}
            reply = run_operation(name, {**values, "bypassed": not slot["bypassed"]})
            good = bool(reply["accepted"]
                        and state(project)[index]["inserts"][0]["bypassed"] != slot["bypassed"])
            refused = run_operation(name, {**values, "plugin": ABSENT, "bypassed": True})
            run_operation(name, {**values, "bypassed": slot["bypassed"]})
        return good, not refused["accepted"], state(project) == before, reply["metrics"]["ms"]

    signal.signal(signal.SIGALRM, _alarm)
    for action in card["actions"]:
        if wanted and action["id"] not in needed:
            continue
        route, name = action["routes"][0], action["id"]
        if name != "open_project":
            logic_robot.check_open(test.get("copy", path))
        if ("copy" in test and name not in ("close_project", "open_project")
                and project != test["copy"].name):
            project = test["copy"].name
            target["project"] = project
            before = state(project)
            strip = before[number - 1]
            names = [s["name"] for s in before]
        runner = (routing_check if name in SENDS
                  else effects_check if name in FX
                  else timeline_check if name in TL
                  else render_check if name in RENDER
                  else track_check if "automation" in name or name.endswith("_track")
                  else project_check if name.endswith(("_project", "_project_as", "_window"))
                  else check)
        try:
            signal.alarm(600)
            positive, negative, unchanged, ms = runner(name)
        except Exception as error:  # no continuation after an uncertain edit
            traceback.print_exc(limit=-6, file=sys.stdout)
            frames = []
            trace = error.__traceback__
            while trace:
                frame = trace.tb_frame
                if frame.f_code.co_name == "_wait_file":
                    target_file = frame.f_locals.get("target")
                    if isinstance(target_file, Path):
                        # Only record paths from the explicit disposable fixture.
                        if target_file.resolve().is_relative_to(path.parent):
                            frames.append({"target": str(target_file),
                                           "exists": target_file.exists(),
                                           "files": [f.name for f in target_file.parent.iterdir()
                                                     if f.suffix.lower() == ".wav"]})
                trace = trace.tb_next
            if frames:
                logic_robot.write(out / "file-wait.json", frames)
            print("  abgebrochen:", type(error).__name__, str(error)[:120], flush=True)
            positive, negative, unchanged, ms = False, False, False, 0
        finally:
            signal.alarm(0)
        try:  # which channel changed; the project may be gone after an abort
            if not unchanged:
                was = {s["name"]: s for s in before}
                for s in state(test["copy"].name if "copy" in test else project):
                    if s["name"] in was and s != was[s["name"]]:
                        print("  changed", s["name"], {k: (was[s["name"]].get(k), v)
                              for k, v in s.items() if was[s["name"]].get(k) != v}, flush=True)
        except Exception as error:
            print("  no comparison:", str(error)[:80], flush=True)
        cases = {"positive": "pass" if positive else "fail",
                 "negative": "pass" if negative else "fail",
                 "control_unchanged": "pass" if unchanged else "fail"}
        print(name, cases, round(ms), "ms", flush=True)
        if set(cases.values()) != {"pass"}:
            logic_robot.write(out / "blocked.json", {"failed": name, "cases": cases,
                                                      "completed": done})
            raise schema.CardError(f"{name}: trial stopped, inspect the disposable copy")
        metrics = verify.timing_metrics([ms], precision=2)
        receipts.append({
            "format": "kb-receipt/1", "mode": "native", "action": name, "route": route["id"],
            "digest": schema.action_digest(card, action, route),
            "plan_sha256": schema.digest(Path(__file__).read_bytes()),
            "oracle": "logic-second-view+readback+restore",
            "host": {k: host[k] for k in ("platform", "os", "arch", "locale", "version", "build")},
            "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(), "runs": 1, "passed": 1, "variants": 1,
            "cases": cases, "metrics": metrics, "ack_reliable": True,
            "path": execpath.fingerprint("adapter", logic_adapter.ADAPTER),
            "adapter": {"library": "app-atlas", "adapter": logic_adapter.ADAPTER,
                        "sha256": logic_adapter.fingerprint()}})
        done.append(name)
    project = test["copy"].name if "copy" in test else project
    logic_robot.check_open(test.get("copy", path))
    schema.need([s for s in placed() if s["name"] in names] == before, "final mixer drift")
    fresh = len(done)
    if prior and wanted:
        same = untouched(card, previous, needed, host, logic_adapter.fingerprint())
        receipts = same + receipts
        done += [r["action"] for r in same]
        print("carried", len(same), "new", fresh, flush=True)
    if done:
        kept = {**card, "version": card["version"] + 1, "actions": [a for a in card["actions"] if a["id"] in done]}
        out.mkdir(parents=True, exist_ok=True)
        schema.need(not status.missing_evidence(kept, receipts), "missing live proof")
        robot.checkpoint(out, kept, receipts)
        (out / f"{kept['id']}-{kept['version']}.kbcard").write_bytes(package.build(kept, receipts))
    print("newly verified", fresh, "retained", len(done) - fresh)


if __name__ == "__main__":
    main(*sys.argv[1:7])
