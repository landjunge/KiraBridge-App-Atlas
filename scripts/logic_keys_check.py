"""Native trial of the key command card, only on an open disposable robot fixture.

python -B scripts/logic_keys_check.py <absolute-fixture> <out>

Three commands run by name, each checked with the live adapter as a second view and put back.
"""

import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from appatlas import (  # noqa: E402
    discover, execpath, logic_adapter, logic_keys, logic_live, logic_robot, logic_tracks, package,
    robot, schema, status, verify)

DRAFT = ROOT / "cards/drafts/logic-keys/card.json"
CYCLE = "Cycle-Modus ein/aus"


def call(adapter, operation, **values):
    names = adapter.OPERATIONS[operation][1]
    reply = adapter.run({"adapter": adapter.ADAPTER, "operation": operation,
                         "params": {n: "{%s}" % n for n in names}}, values)
    print("  ", operation, values.get("command", ""), reply["accepted"], reply["error"], flush=True)
    return reply


def state(project):
    """Channels, tracks and regions through the live adapter, without the selection."""
    tracks = call(logic_adapter, "tracks", project=project)["value"]["tracks"]
    regions = call(logic_adapter, "regions", project=project)["value"]["regions"]
    return (call(logic_adapter, "mixer", project=project)["value"]["strips"],
            [{k: v for k, v in t.items() if k != "focused"} for t in tracks],
            [{k: v for k, v in r.items() if k != "selected"} for r in regions])


def check(name, project):
    """(positive, negative, unchanged, ms)"""
    before = state(project)
    if name == "search_commands":
        reply = call(logic_keys, name, text="Projekt sichern unter")
        rows = reply["value"]["commands"]
        # Second view: the key Logic shows in its own menu for the same command.
        menu = logic_tracks._shortcut(logic_live.logic(), ("Ablage", "Sichern unter …"))
        good = len(rows) == 1 and menu == logic_keys.parse(rows[0]["key"], logic_keys._layout())
        refused = call(logic_keys, name, text="x")
    elif name == "run_command":
        one = {"project": project, "area": logic_keys.GLOBAL, "command": CYCLE}
        cycle = [call(logic_adapter, "transport", project=project)["value"]["cycle"]]
        reply = call(logic_keys, name, **one)
        cycle.append(call(logic_adapter, "transport", project=project)["value"]["cycle"])
        refused = call(logic_keys, name, **{**one, "command": "Marker löschen"})
        back = call(logic_keys, name, **one)
        cycle.append(call(logic_adapter, "transport", project=project)["value"]["cycle"])
        good = back["accepted"] and cycle[0] == cycle[2] != cycle[1]
    else:
        schema.need(call(logic_adapter, "add_track", project=project)["accepted"], "no test track")
        added = state(project)
        schema.need(len(added[1]) == len(before[1]) + 1, "test track missing")
        one = {"project": project, "area": "Spuren und Editoren im Hauptfenster",
               "command": "Spur löschen"}
        refused = call(logic_keys, name, **{**one, "area": logic_keys.GLOBAL, "command": CYCLE})
        reply = call(logic_keys, name, **one)
        good = True
    unchanged = state(project) == before
    return bool(reply["accepted"] and good), not refused["accepted"], unchanged, \
        reply["metrics"]["ms"]


def main(project, out):
    card = schema.validate(json.loads(DRAFT.read_bytes()))
    host, app = discover.host(), discover.macos_app("/Applications/Logic Pro.app")[0]
    host.update(version=app["version"], build=app["build"], app_id=app["id"])
    schema.need(status.compatibility(card, host) == "ok", "unsupported Logic build")
    path = Path(project)
    project = logic_robot.check_fixture(path)
    schema.need(not Path(out).resolve().is_relative_to(path), "output inside fixture")
    out = robot.fresh_output(out)
    (path.parent / "attempted").touch(exist_ok=False)
    receipts = []
    for action in card["actions"]:
        logic_robot.check_open(path)
        name, route = action["id"], action["routes"][0]
        positive, negative, unchanged, ms = check(name, project)
        cases = {"positive": "pass" if positive else "fail",
                 "negative": "pass" if negative else "fail",
                 "control_unchanged": "pass" if unchanged else "fail"}
        print(name, cases, round(ms), "ms", flush=True)
        schema.need(set(cases.values()) == {"pass"}, f"{name}: stopped, inspect the copy")
        receipts.append({
            "format": "kb-receipt/1", "mode": "native", "action": name, "route": route["id"],
            "digest": schema.action_digest(card, action, route),
            "plan_sha256": schema.digest(Path(__file__).read_bytes()),
            "oracle": "logic-second-view+readback+restore",
            "host": {k: host[k] for k in ("platform", "os", "arch", "locale", "version", "build")},
            "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(), "runs": 1, "passed": 1, "variants": 1,
            "cases": cases, "metrics": verify.timing_metrics([ms], precision=2),
            "ack_reliable": True, "path": execpath.fingerprint("adapter", logic_keys.ADAPTER),
            "adapter": {"library": "app-atlas", "adapter": logic_keys.ADAPTER,
                        "sha256": logic_keys.fingerprint()}})
        time.sleep(0.5)
    schema.need(not status.missing_evidence(card, receipts), "missing live proof")
    out.mkdir(parents=True, exist_ok=True)
    robot.checkpoint(out, card, receipts)
    (out / f"{card['id']}-{card['version']}.kbcard").write_bytes(package.build(card, receipts))
    print("verified", len(receipts))


if __name__ == "__main__":
    main(*sys.argv[1:3])
