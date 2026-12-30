"""Compile Logic cards, control bindings and stateful recheck plans without opening a session."""

import json
import math
import re
from pathlib import Path

from . import logic, logic_adapter, package, robot, schema, search, status

APP = "com.apple.logic10"
# Ordered lifecycles. The first and last actions acquire and release the fixture.
TRACK = ("add_track", "rename_track", "create_automation", "automation_points",
         "set_automation_value", "move_automation_point", "clear_automation", "delete_track")
GROUPS = (
    (TRACK, ("add_track", "delete_track")),
    (TRACK[2:-1], ("rename_track", "create_automation", "clear_automation")),
    (("save_project_as", "close_project", "open_project"),
     ("save_project_as", "close_project", "open_project")),
    (("add_send", "set_send_level", "set_send_mode", "set_send_bypass", "remove_send", "set_input"),
     ("add_send", "remove_send")),
    (("replace_effect", "open_effect_window", "presets", "load_preset", "move_effect"),
     ("replace_effect", "move_effect")),
    (("presets", "load_preset"), ("open_effect_window", "presets")),
    (("split_region", "move_region", "delete_region"), ("split_region", "move_region", "delete_region")),
    (("create_marker", "delete_marker"), ("create_marker", "delete_marker")),
)


def scenario(card, requested):
    """Expand setup and cleanup transitively. Never schedule an action twice."""
    order = [a["id"] for a in card["actions"]]
    selected = set(requested) or set(order)
    schema.need(selected <= set(order), "unknown Logic action")
    while True:
        before = selected.copy()
        for triggers, lifecycle in GROUPS:
            if selected.intersection(triggers):
                selected.update(lifecycle)
                sequence = [name for name in triggers if name in selected]
                schema.need([n for n in order if n in sequence] == sequence,
                            "broken Logic fixture ordering")
        if before == selected:
            break
    schema.need(selected <= set(order), "missing Logic fixture action")
    return [n for n in order if n in selected]


def compile_card(template, adapter):
    """Rebuild executable routes from the installed operation signature and typed vocabulary."""
    schema.validate(template)
    suffix = "live" if adapter is logic_adapter else "project"
    schema.need(template["id"] == f"macos.{APP}.{suffix}" and template["app"]["id"] == APP
                and template["format"] == schema.FORMAT_2, "wrong Logic template")
    actions = []
    seen = set()
    for action in template["actions"]:
        name = action["id"].replace("-", "_")
        schema.need(name in adapter.OPERATIONS and name not in seen, "unknown or duplicate operation")
        seen.add(name)
        writes, params, _ = (adapter.OPERATIONS[name] if adapter is logic_adapter
                             else (False, ("project",), None))
        route = {"kind": "adapter", "adapter": adapter.ADAPTER, "operation": name,
                 "id": "ax" if adapter is logic_adapter else "files",
                 "params": {key: "{" + key + "}" for key in params}}
        schema.need(action["routes"] == [route] and set(params) == set(action["params"])
                    and writes == (action["effect"] != "read"), f"Logic contract drift: {name}")
        actions.append({**action, "routes": [route]})
    schema.need(seen == set(adapter.OPERATIONS), "missing Logic vocabulary: "
                + ", ".join(sorted(set(adapter.OPERATIONS) - seen)))
    return schema.validate({**template, "actions": actions})


def verified(card, adapter, history):
    """A historical trial is eligible only for this execution path, adapter and contract."""
    kept, proofs, gaps = [], [], []
    code = adapter.fingerprint()
    compat = card["compat"]
    for action in card["actions"]:
        route, = action["routes"]
        matched = []
        for build in compat["builds"]:
            for arch in compat["archs"]:
                for language in compat["locales"]:
                    host = {**build, "arch": arch, "locale": language, "platform": "macos",
                            "adapters": {adapter.ADAPTER: code}}
                    matched.extend(status.matching(card, action, route, history, host))
        if matched:
            kept.append(action)
            proofs.extend(matched)
        else:
            gaps.append(action["id"])
    return {**card, "actions": kept}, proofs, gaps


def limits(row, *, trial=False):
    lo, hi = row.get("raw_min"), row.get("raw_max")
    if (row["type"] != "number" or row["enabled"] is not True
            or row.get("write_step") not in (("verified", "not_tested") if trial else ("verified",))
            or re.fullmatch(r"unused(?:[ _-]*\d+)?", row["name"], re.I)
            or not all(type(v) in (float, int) and math.isfinite(v) for v in (lo, hi))):
        return None
    low, high = max(-1000000, math.ceil(lo)), min(1000000, math.floor(hi))
    return [low, high] if low < high else None


def instrument(profile, card, *, trials=()):
    """Compile typed calls against existing routes, never infer writes from a label."""
    rows = profile["parameters"]
    schema.need(profile["schema"] == "kb-synthcard/1" and len(rows) == profile["parameter_count"]
                and len({r["id"] for r in rows}) == len(rows), "invalid Logic controls")
    actions = {a["id"]: a for a in card["actions"]}
    bindings = {}
    for key in ("parameters", "set_parameter"):
        if key in actions:
            action = actions[key]
            bindings[key] = schema.action_digest(card, action, action["routes"][0])
    controls = []
    for row in rows:
        record = {k: row[k] for k in ("id", "name", "type", "section", "write_step")}
        bounds = limits(row, trial=row["id"] in trials)
        if "set_parameter" in bindings and "parameters" in bindings and bounds:
            record["range"] = bounds
        controls.append(record)
    return {"instrument": profile["instrument"], "source": schema.digest(profile),
            "card": card["id"], "bindings": bindings, "controls": controls}


def bind(profile, card, snapshot, identifier, raw, *, trial=False):
    """Materialize one call after a fresh parameters read. No implicit dispatch or retry."""
    actions = {a["id"]: a for a in card["actions"]}
    schema.need(snapshot["plugin"] == profile["instrument"] and snapshot["window"].strip(),
                "wrong Logic plug-in")
    expected = [r for r in profile["parameters"] if r["id"] == identifier]
    current = [r for r in snapshot["parameters"] if r["id"] == identifier]
    schema.need(len(expected) == len(current) == 1 and {"parameters", "set_parameter"} <= actions.keys(),
                "missing or ambiguous control")
    row, observed = expected[0], current[0]
    for key in ("name", "section", "type", "enabled", "raw_min", "raw_max"):
        schema.need(observed.get(key) == row.get(key), "control changed")
    bounds = limits(row, trial=trial)
    schema.need(bounds and type(raw) is int and bounds[0] <= raw <= bounds[1],
                "control or value not verified")
    action = actions["set_parameter"]
    return {"card": card["id"], "action": "set_parameter",
            "digest": schema.action_digest(card, action, action["routes"][0]),
            "params": {"window": snapshot["window"], "plugin": snapshot["plugin"],
                       "parameter": identifier, "raw": raw}}


def write(path, data):
    path.write_bytes(schema.canonical(data) + b"\n")


def build(root, out, requested=(), *, visible=False, source=None, bundle=None,
          capture=None):
    root = Path(root)
    if source:
        schema.need(not Path(out).resolve().is_relative_to(Path(source).resolve()),
                    "output inside project")
    out = robot.fresh_output(out)
    dist = out / "packages"
    dist.mkdir()
    report = {"cards": {}, "profiles": 0, "controls": 0, "numeric_candidates": 0}
    if bundle:
        from . import discover, inventory
        app = discover.macos_app(bundle)[0]
        schema.need(app["id"] == APP, "not Logic Pro")
        listing = inventory.merge(app, [quick_help(bundle)])
        schema.need(listing["functions"], "no Logic QuickHelp found")
        write(out / "inventory.json", listing)
        report["documented_controls"] = len(listing["functions"])
    for suffix, adapter in (("project", logic), ("live", logic_adapter)):
        draft = root / "cards/drafts" / ("logic-" + suffix) / "card.json"
        card = compile_card(json.loads(draft.read_bytes()), adapter)
        items = [package.read(p) for p in sorted(
            (root / "dist/macos").glob(card["id"] + "-*.kbcard"))]
        schema.need(all(i["card"]["id"] == card["id"] for i in items), "wrong Logic archive")
        active, _ = package.split_versions(items)
        history = [r for i in items for r in i["receipts"]]
        kept, proofs, gaps = verified(card, adapter, history)
        write(out / (suffix + ".draft.json"), card)
        info = {"adapter_sha256": adapter.fingerprint(), "operations": len(card["actions"]),
                "historical_matches": len(kept["actions"]), "needs_trial": gaps}
        report["cards"][suffix] = info
        if proofs:
            existing = active[0]
            if kept != existing["card"]:
                kept["version"] = max(kept["version"], existing["card"]["version"] + 1)
            raw = package.build(kept, proofs, existing["icon"])
            checked = package.load(raw)
            schema.need(not status.missing_evidence(kept, checked["receipts"]), "proof mismatch")
            info["sha256"] = checked["sha256"]
            (dist / f"{kept['id']}-{kept['version']}.kbcard").write_bytes(raw)
        if suffix == "live":
            if visible or capture:
                from . import discover
                app = discover.macos_app("/Applications/Logic Pro.app")[0]
                host = {**discover.host(), **app, "app_id": app["id"]}
                schema.need(status.compatibility(kept, host) == "ok", "unsupported Logic build")
                report["read_only"] = observe(kept, capture, out)
            report["live_plan"] = scenario(card, requested or gaps) if requested or gaps else []
            folder = out / "instruments"
            folder.mkdir()
            drafts = out / "instrument-drafts"
            drafts.mkdir()
            generated = set()
            for group in ("logic", "logic-au"):
                for path in sorted((root / "cards/synths" / group).glob("*.json")):
                    data = instrument(json.loads(path.read_bytes()), kept)
                    write(folder / (group + "-" + path.name), data)
                    if "parameters" in data["bindings"]:
                        draft = synth_card(data, kept)
                        schema.need(draft["id"] not in generated, "ambiguous plug-in")
                        generated.add(draft["id"])
                        write(drafts / (draft["id"] + ".json"), draft)
                    report["profiles"] += 1
                    report["controls"] += len(data["controls"])
                    report["numeric_candidates"] += sum("range" in r for r in data["controls"])
    report["instrument_drafts"] = len(generated)
    search.write(dist, root / "cards")
    routes = json.loads((root / "docs/contracts/logic-control-routes-v1.json").read_bytes())
    supported = {(r["adapter"], r["operation"]) for p in dist.glob("*.kbcard")
                 for a in package.read(p)["card"]["actions"] for r in a["routes"]}
    report["unbound_routes"] = [r["id"] for r in routes["routes"]
                                if (r.get("adapter"), r.get("operation")) not in supported]
    if source:
        report["fixture"] = str(fixture(source, out))
    write(out / "report.json", report)
    return {"out": str(out), **report}


def windows_clear(app):
    """Logic reports ordinary instrument editors as AXDialog too. Reject all other panels."""
    from . import logic_live as live, logic_render
    windows = live.attr(app, "AXWindows")
    if not windows:
        return False
    for window in windows:
        if live.attr(window, "AXRole") == "AXHelpTag":
            continue
        if any(live.attr(c, "AXRole") == "AXSheet" for c in live.kids(window)):
            return False
        if live.attr(window, "AXSubrole") != "AXStandardWindow":
            if not logic_render._is_plugin_window(window):
                return False
    return True


def observe(card, capture=None, out=None):
    """Read only already-visible data. Never retain titles, track names, values or paths."""
    from . import logic_live

    app = logic_live.logic()
    project, _ = logic_live.project_window(app)
    routes = {a["id"]: a["routes"][0] for a in card["actions"] if a["effect"] == "read"}

    def read(key):
        route = routes[key]
        schema.need(route["operation"] == key and not logic_adapter.OPERATIONS[key][0],
                    "unexpected operation")
        reply = logic_adapter.run(route, {"project": project})
        if not reply["accepted"]:
            return None
        value = reply["value"]
        schema.need(value["project"] == project and windows_clear(app), "project or dialog changed")
        return value

    before = read("transport")
    schema.need(before and before.get("playing") is False and before.get("recording") is False,
                "transport not idle")
    result = {"transport": "idle"}
    for key, field in (("tracks", "tracks"), ("mixer", "strips")):
        if key in routes:
            observed = read(key)
            result[key] = len(observed[field]) if observed else None
    if capture:
        window, plugin = capture
        reply = logic_adapter.run(routes["parameters"], {"window": window, "plugin": plugin})
        schema.need(reply["accepted"], "plug-in controls not available")
        profile = captured_profile(reply["value"])
    schema.need(logic_live.project_window(app)[0] == project and read("transport") == before,
                "project or transport drift")
    if capture:
        data = instrument(profile, card)
        write(out / "capture.json", profile)
        write(out / "capture.draft.json", synth_card(data, card))
        result["captured"] = profile["parameter_count"]
    return result


def captured_profile(snapshot):
    """Observe an unknown effect or instrument. Discard project, values and display text."""
    rows = []
    for item in snapshot["parameters"]:
        row = {k: item[k] for k in ("name", "id", "section", "type", "enabled")}
        if row["type"] == "number":
            row.update(raw_min=item["raw_min"], raw_max=item["raw_max"])
        rows.append({**row, "write_step": "not_tested"})
    schema.need(rows, "empty Controls view")
    return {"schema": "kb-synthcard/1", "instrument": snapshot["plugin"],
            "parameter_count": len(rows), "parameters": rows, "write_verified_count": 0,
            "evidence": {"parameters": "read_in_logic", "write_in_logic": "not_tested",
                         "audible": "not_tested"}}


def fixture(source, folder):
    """Make a unique disposable copy from an explicit test package. Never launch Logic."""
    import shutil
    import stat
    import tempfile

    source = Path(source)
    schema.need(not source.is_symlink() and source.is_dir(), "expected a test package")
    source = source.resolve()
    schema.need(not folder.resolve().is_relative_to(source), "output inside project")
    logic.metadata(source)
    for path in source.rglob("*"):
        mode = path.lstat().st_mode
        schema.need(stat.S_ISREG(mode) or stat.S_ISDIR(mode), "link or special file in fixture")
    sandbox = Path(tempfile.mkdtemp(dir=folder, prefix="Atlas-Probe-")).resolve()
    target = sandbox / (sandbox.name + ".logicx")
    shutil.copytree(source, target, symlinks=True)
    schema.need(not any(p.is_symlink() for p in target.rglob("*")), "link in copy")
    write(sandbox / "fixture.json", identity(target))
    return target


def identity(path):
    stat = path.stat()
    return {"path": str(path), "device": stat.st_dev, "inode": stat.st_ino}


def check_fixture(path):
    """Fail before any UI write, including playhead and window setup."""
    path = Path(path)
    schema.need(path == path.resolve() and path.parent.name.startswith("Atlas-Probe-")
                and path.name == path.parent.name + ".logicx" and path.is_dir(),
                "expected absolute robot fixture path")
    schema.need(json.loads((path.parent / "fixture.json").read_bytes()) == identity(path),
                "fixture changed")
    return check_open(path)


def check_open(path):
    from . import logic_live, logic_project
    app = logic_live.logic()
    name, window = logic_live.project_window(app)
    actual = logic_project._path(window)
    schema.need(name in (path.name, path.stem) and actual and actual.resolve() == path,
                "wrong open Logic project")
    now = logic_live.transport(name)
    schema.need(now.get("playing") is False and now.get("recording") is False
                and windows_clear(app), "transport not idle")
    return name


def synth_card(data, card):
    """Specialize reviewed routes into a new draft. The narrower digest needs its own trials."""
    from .discover import slug

    plugin = data["instrument"]
    key = slug(plugin)
    ops = {a["id"]: a for a in card["actions"]}
    choice = {"type": "choice", "choices": [plugin]}
    read = ops["parameters"]
    actions = [{**read, "title": plugin + " – Regler lesen",
                "intents": {"de": [plugin + " Regler lesen"], "en": ["Read " + plugin + " controls"]},
                "params": {**read["params"], "plugin": choice}}]
    for row in data["controls"]:
        if "range" not in row:
            continue
        write_action = ops["set_parameter"]
        lo, hi = row["range"]
        params = {**write_action["params"], "plugin": choice,
                  "parameter": {"type": "choice", "choices": [row["id"]]},
                  "raw": {"type": "integer", "min": lo, "max": hi}}
        title = " – ".join(filter(None, (plugin, row["section"], row["name"])))
        actions.append({**write_action, "id": "set." + row["id"], "params": params,
                        "title": title + " einstellen", "intents": {
                            "de": [title + " einstellen"], "en": ["Set " + title]}})
    return schema.validate({**card, "id": f"macos.{APP}.instrument.{key}", "version": 1,
                            "origin": {"author": "App Atlas robot", "sources": [data["source"]]},
                            "actions": actions})


def quick_help(bundle):
    """Join local DE/EN control labels by Apple's keys. Neither help text nor keypresses are run."""
    import plistlib

    functions, sources = {}, []
    for locale in ("en", "de"):
        file = Path(bundle) / "Contents/Resources" / (locale + ".lproj") / "QuickHelp.plist"
        if not file.is_file():
            continue
        raw = file.read_bytes()
        source = "Logic QuickHelp " + locale
        sources.append({"kind": "quick_help", "name": source, "sha256": schema.digest(raw)})
        for key, entry in plistlib.loads(raw).items():
            title = entry.get("_LOCALIZABLE_", {}).get("Title")
            if not isinstance(title, str) or not title.strip():
                continue
            item = functions.setdefault(key, {"id": "logic.help." + schema.digest(key)[:24],
                                              "sources": [], "titles": {}, "detail": key})
            item["titles"][locale] = " ".join(title.split())
            item["title"] = item["titles"][locale]
            item["sources"].append(source)
    return {"sources": sources, "functions": [functions[k] for k in sorted(functions)]}
