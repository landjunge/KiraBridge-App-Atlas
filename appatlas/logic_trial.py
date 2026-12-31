"""One-shot native trials of generated instrument cards, restricted to robot copies."""

import json
import platform
from datetime import datetime, timezone
from pathlib import Path

from . import (discover, execpath, logic_adapter, logic_live, logic_robot, logic_write,
               package, robot, schema, search, status, verify)


def exercise(profile, base, card, window, identifiers, guard):
    """Run through the card adapter. On ambiguous state, stop before any more writes."""
    actions = {a["id"]: a for a in card["actions"]}
    read = actions["parameters"]["routes"][0]
    plugin = profile["instrument"]
    here = {"window": window, "plugin": plugin}

    def snapshot():
        guard()
        result = logic_adapter.run(read, here)
        value = result["value"]
        schema.need(result["accepted"] and value["plugin"] == plugin and value["window"] == window,
                    "controls not bound")
        return value, result["metrics"]["ms"]

    before, ms = snapshot()
    rows = {r["id"]: r for r in before["parameters"]}
    schema.need(rows and len(rows) == len(before["parameters"])
                and list(rows) == [r["id"] for r in profile["parameters"]], "control layout drift")
    wrong = {**here, "window": "Atlas-absent-" + schema.digest(here)}
    refused = logic_adapter.run(read, wrong)
    schema.need(refused["error"] == "plugin_window_not_open" and snapshot()[0] == before, "negative read failed")
    timings = {"parameters": ms}
    schema.need(len(identifiers) == len(set(identifiers)), "duplicate trial")
    plans = []
    for key in identifiers:
        schema.need("set." + key in actions, "not a suitable numeric control")
        action = actions["set." + key]
        raw = rows[key]["raw"]
        schema.need(type(raw) in (float, int) and int(raw) == raw, "cannot restore raw value")
        initial = int(raw)
        target = initial + 1 if initial < action["params"]["raw"]["max"] else initial - 1
        params = [logic_robot.bind(profile, base, before, key, v, trial=True)["params"]
                  for v in (target, initial)]
        plans.append((action, key, params))

    for action, key, (change, restore) in plans:
        route = action["routes"][0]
        schema.need(snapshot()[0] == before, "control state changed")
        try:
            logic_write.parameter(wrong["window"], plugin, key, change["raw"], False)
        except logic_live.LogicError as exc:
            schema.need(str(exc) == "plugin_window_not_open", "unexpected rejection")
        else:
            raise schema.CardError("negative preview succeeded")
        guard()
        reply = logic_adapter.run(route, change)
        after, _ = snapshot()
        observed = {r["id"]: r for r in after["parameters"]}
        schema.need(list(observed) == list(rows) and len(after["parameters"]) == len(rows)
                    and reply["accepted"] and reply["value"]["before"]["raw"] == restore["raw"]
                    and observed[key]["raw"] == change["raw"]
                    and {k: v for k, v in rows.items() if k != key}
                    == {k: v for k, v in observed.items() if k != key},
                    "uncertain parameter or collateral change")
        logic_robot.bind(profile, base, after, key, restore["raw"], trial=True)
        guard()
        back = logic_adapter.run(route, restore)
        schema.need(back["accepted"] and snapshot()[0] == before, "restore failed")
        timings[action["id"]] = reply["metrics"]["ms"]
    return timings


def trial(root, path, window, profile_path, identifiers, out, *, all_verified=False):
    profile = json.loads(profile_path.read_bytes())
    if all_verified:
        schema.need(not identifiers, "choose a single selection mode")
        identifiers = [r["id"] for r in profile["parameters"] if logic_robot.limits(r)]
        schema.need(identifiers, "no verified numeric controls")
    template = json.loads((root / "cards/drafts/logic-live/card.json").read_bytes())
    base = logic_robot.compile_card(template, logic_adapter)
    card = logic_robot.synth_card(logic_robot.instrument(profile, base, trials=identifiers), base)
    app = discover.macos_app("/Applications/Logic Pro.app")[0]
    host = {**discover.host(), "version": app["version"], "build": app["build"]}
    schema.need(status.compatibility(card, {**host, "app_id": app["id"]}) == "ok",
                "unsupported Logic build")
    schema.need(not out.resolve().is_relative_to(path.resolve()), "output inside project")

    def guard():
        project = logic_robot.check_fixture(path)
        strips = logic_live.mixer(project)["strips"]
        schema.need(sum(row["name"] == window for row in strips) == 1, "ambiguous test strip")

    guard()
    (path.parent / "attempted").touch(exist_ok=False)
    out = robot.fresh_output(out)
    try:
        times = exercise(profile, base, card, window, identifiers, guard)
    except Exception as exc:
        logic_robot.write(out / "blocked.json", {"outcome": "inspect_fixture",
                                               "error": type(exc).__name__})
        raise
    kept = {**card, "actions": [a for a in card["actions"] if a["id"] in times]}
    receipts = []
    for action in kept["actions"]:
        route, = action["routes"]
        receipts.append({
            "format": "kb-receipt/1", "mode": "native", "action": action["id"], "route": route["id"],
            "digest": schema.action_digest(kept, action, route), "host": host,
            "plan_sha256": schema.digest(Path(__file__).read_bytes() +
                                        Path(logic_robot.__file__).read_bytes()),
            "oracle": "logic-control-readback+neighbours+restore",
            "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(), "runs": 1, "passed": 1, "variants": 1,
            "cases": {k: "pass" for k in status.REQUIRED}, "ack_reliable": True,
            "metrics": verify.timing_metrics([times[action["id"]]], precision=2),
            "path": execpath.fingerprint("adapter", logic_adapter.ADAPTER),
            "adapter": {"library": "app-atlas", "adapter": logic_adapter.ADAPTER,
                        "sha256": logic_adapter.fingerprint()}})
    schema.need(not status.missing_evidence(kept, receipts), "missing trial evidence")
    raw = package.build(kept, receipts)
    package.load(raw)
    robot.checkpoint(out, kept, receipts)
    (out / f"{kept['id']}-{kept['version']}.kbcard").write_bytes(raw)
    search.write(out, root / "cards")
    return {"out": str(out), "tested_once": list(times), "sha256": schema.digest(raw)}
