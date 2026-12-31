"""Documentation -> candidates -> native trials -> card. Only passing candidates get in."""

import json
import tempfile
import time
from copy import deepcopy
from pathlib import Path

from . import (discover, execpath, fingerprints, frameworks, handbook, inventory, jxa, package,
               pathway, schema, status)
from .apps import PROVIDERS
from .verify import NAMES, receipt, series

VALUE_TYPES = {"text": "text", "boolean": "boolean", "integer": "integer"}


def document(app_bundle, locale, cache, fetch, *, allow_missing=False):
    """Inventory from the scripting dictionary, App Intents and the user guide."""
    app, parts, gaps = discover.macos_app(app_bundle)
    try:
        dictionary = jxa.dictionary(app_bundle)
    except jxa.Blocked as exc:
        if not allow_missing:
            raise
        gaps.append(str(exc))
        dictionary = {"classes": {}, "commands": {}}
    source = "scripting dictionary"
    functions = []
    for cls in dictionary["classes"]:
        for prop, spec in jxa.properties(dictionary, cls).items():
            for verb in ("get", "set") if spec["writable"] else ("get",):
                functions.append({"id": discover.slug(verb, cls, prop), "title":
                                  f"{verb} {cls}.{prop}", "detail": spec["type"],
                                  "sources": [source], "property": {"command": verb,
                                  "class": cls, "property": prop}})
    functions += [discover.function("script", name, source) for name in dictionary["commands"]]
    # Legacy apps such as TextEdit supply a generated dictionary only.
    if functions and discover.NO_INTERFACE in gaps:
        gaps.remove(discover.NO_INTERFACE)
    parts.append({"sources": [{"kind": "scripting_dictionary", "name": source}],
                  "functions": functions})
    if app.get("id") == "com.apple.logic10":
        from .logic_robot import quick_help
        parts.append(quick_help(app_bundle))
    guide, gap = handbook.load(app, locale, discover.host()["os"], cache, fetch)
    if gap:
        gaps.append(gap)
    return app, dictionary, inventory.merge(app, parts, guide), gaps


def action_for(identifier, route, params, effect):
    title = " ".join(filter(None, (route["command"], route["class"], route.get("property"))))
    capability = ".".join(filter(None, (route["class"], route["command"], route.get("property"))))
    action = {"id": identifier, "title": title, "effect": effect, "params": params,
            "capability": capability.replace(" ", "-"),
            "routes": [{"id": "jxa", "kind": "apple_event", **route}]}
    if any(spec["type"] == "output_file" for spec in params.values()):
        action["on_existing"] = "fail"
    return action


def as_values(ref):
    """A provider names an object by one string, or by several parameters for nested items."""
    return dict(ref) if isinstance(ref, dict) else {"object": ref}


def _property_plans(provider, cls, prop, spec, plans, skipped, only=None):
    """The get and set plan of one property. Asking the provider may call the app."""
    obj = {"type": "app_object"}
    get_id = discover.slug("get", cls, prop)
    if not only or get_id in only:
        ref = provider.fresh(cls)
        try:
            expected = provider.expected(cls, prop, ref)
        except jxa.Uncertain as exc:
            # This expectation reads only. An uncertain fixture creation must escape instead.
            skipped[get_id] = f"test preparation failed: {exc}"
            return
        if expected is None:
            skipped[get_id] = "no independent expectation for this property"
        else:
            def read(number, cls=cls, prop=prop):
                target = provider.fresh(cls)
                match, _ = provider.expected(cls, prop, target)
                return as_values(target), lambda reply: match(reply["value"])
            route = {"command": "get", "class": cls, "property": prop}
            params = {key: obj if key == "object" else {"type": "text"} for key in as_values(ref)}
            plans.append((action_for(get_id, route, params, "read"), read, expected[1]))
    if not spec["writable"]:
        return
    set_id = discover.slug("set", cls, prop)
    if only and set_id not in only:
        return
    kind = VALUE_TYPES.get(spec["type"])
    scratch = provider.scratch(cls) if kind else None
    if not kind or provider.change(cls, prop, scratch, 0) is None:
        skipped[set_id] = f"no automatic write scenario (type {spec['type']})"
        return

    def write(number, cls=cls, prop=prop):
        ref = provider.scratch(cls)
        value, holds = provider.change(cls, prop, ref, number)
        if holds():
            raise RuntimeError("expected state already holds before the call")
        return {**as_values(ref), "value": value}, lambda reply: holds()
    route = {"command": "set", "class": cls, "property": prop}
    params = {key: obj if key == "object" else {"type": "text"}
              for key in as_values(scratch)}
    params["value"] = {"type": kind}
    oracle = provider.write_oracle
    plans.append((action_for(set_id, route, params, "write"), write, oracle))


def candidates(provider, dictionary, only=None):
    """Yields (action, prepare(n) -> (values, check(reply)), oracle) and collects skips."""
    skipped = {}
    plans = []
    for cls in provider.classes:
        if cls not in dictionary["classes"]:
            continue
        for prop, spec in jxa.properties(dictionary, cls).items():
            try:
                _property_plans(provider, cls, prop, spec, plans, skipped, only)
            except (OSError, RuntimeError, jxa.Blocked) as exc:
                # One slow or failing preparation must not abort the whole build.
                planned = {action["id"] for action, _, _ in plans}
                for verb in ("get", "set") if spec["writable"] else ("get",):
                    identifier = discover.slug(verb, cls, prop)
                    if identifier not in planned:
                        skipped[identifier] = f"test preparation failed: {exc}"
    for identifier, route, params, prepare, effect, oracle in provider.scenarios():
        plans.append((action_for(identifier, route, params, effect), prepare, oracle))
    for action, _, _ in plans:
        skipped.pop(action["id"], None)  # a scenario covers what the automatic loop could not
    for name in dictionary["commands"]:
        identifier = discover.slug("script", name)
        if not any(a["id"] == identifier or a["id"].startswith(identifier + ".")
                   for a, _, _ in plans):
            skipped[identifier] = provider.excluded.get(name, "no automatic test scenario")
    return plans, skipped


NATIVE_EXECUTE = jxa.execute


def trial(provider, bundle, action, prepare, runs, execute=NATIVE_EXECUTE):
    """Returns (series result, reason for failure or None)."""
    route = action["routes"][0]
    notes = []
    # Providers of powerful apps refuse every object they did not create, before the call.
    guard = getattr(provider, "guard", lambda values: None)

    # Providers that name their objects get a different, realistic name in every run.
    varies, used = hasattr(provider, "suffix"), []

    def once(number):
        if varies:
            provider.suffix = NAMES[number % len(NAMES)]
        used.append(provider.suffix if varies else "")
        values, check = prepare(number + 1)
        guard(values)
        before = provider.snapshot()
        started = time.perf_counter()
        try:
            reply, ms = execute(bundle, route, values)
        except jxa.Blocked as exc:
            notes.append(str(exc))
            return "blocked", {}, True
        except jxa.Uncertain as exc:
            notes.append(str(exc))
            return "uncertain", {}, True
        try:
            ok = reply["ok"] and check(reply)
        except (OSError, RuntimeError, TypeError) as exc:
            notes.append(f"check failed: {type(exc).__name__}: {exc}")
            ok = False
        if not reply["ok"]:
            notes.append(reply["error"])
        elif not ok and not notes:
            notes.append("result differs from the expected state")
        if provider.snapshot() != before:
            notes.insert(0, "control object changed")
            ok = False
        return ("pass" if ok else "fail"), {
            "ms": ms, "checked_ms": (time.perf_counter() - started) * 1000}, True

    def negative():
        """Same call on an object that does not exist must be refused and change nothing."""
        cls = route["class"]
        if varies:
            provider.suffix = ""
        values, _ = prepare(runs + 1)
        key = "object" if "object" in values else "container"
        values[key] = provider.missing("folder" if key == "container" else cls)
        guard(values)
        before = provider.snapshot()
        try:
            reply, _ = execute(bundle, route, values)
        except (jxa.Blocked, jxa.Uncertain) as exc:
            notes.append(f"negative: {exc}")
            return ("uncertain" if isinstance(exc, jxa.Uncertain) else "blocked"), {}, False
        refused = ((not reply["ok"] and reply.get("error") == "no such object")
                   or (reply["ok"] and route["command"] == "exists" and reply["value"] is False))
        unchanged = provider.snapshot() == before
        if not unchanged:
            notes.insert(0, "control object changed")
        elif not refused:
            notes.append("negative case was not refused cleanly")
        return ("pass" if unchanged and refused else "fail"), {}, refused

    result = series(once, negative, runs)
    result["variants"] = len(set(used[:result["passed"]]))
    result["simulated"] = execute is not NATIVE_EXECUTE
    result["path"] = execpath.fingerprint("apple_event", provider.app_id) if hasattr(
        provider, "app_id") else execpath.fingerprint("apple_event")
    if notes and varies and result["passed"] < runs:
        notes[0] += f" (object name suffix {used[-1]!r})"
    passed = result["passed"] == runs and result["cases"].get("negative") == "pass"
    return result, None if passed else (notes[0] if notes else "did not pass")


def current(library, provider):
    """True if the installed card already covers this app build, language and architecture."""
    if not Path(provider.bundle).exists():
        return True
    app = discover.macos_app(provider.bundle)[0]
    host = discover.host()
    host.update(version=app["version"], build=app["build"], app_id=app["id"],
                adapter=jxa.fingerprint())
    item = active(library, "macos." + app["id"].lower())
    return bool(item and not item["revoked"] and all(
        proven(item, action, host) for action in item["card"]["actions"]))


def active(library, card_id):
    return next((i for i in library.cards("macos")
                 if i.get("card", {}).get("id") == card_id), None)


def proven(item, action, host):
    card = item["card"]
    return (status.compatibility(card, host) == "ok" and
            all(status.route_status(card, action, route, item["receipts"], host)
                in ("tested_once", "reported", "native_verified", "approved")
                for route in action["routes"]))


def preserve(previous, card, receipts):
    """Additive patch only. Keep all old routes, proofs, origin, icon and activation history."""
    old = previous["card"]
    if any(old[key] != card[key] for key in ("id", "format", "compat", "app", "platform")):
        raise schema.CardError("different manifest or build: review staged candidate")
    actions = {a["id"]: a for a in old["actions"]}
    for new in card["actions"]:
        original = actions.get(new["id"])
        if original:
            keys = ("params", "capability", "effect", "on_existing", "layer")
            if any(new.get(k) != original.get(k) for k in keys):
                raise schema.CardError("changed action contract: review staged candidate")
            routes = {r["id"]: r for r in original["routes"]}
            for route in new["routes"]:
                if routes.get(route["id"], route) != route:
                    raise schema.CardError("changed route: review staged candidate")
                routes[route["id"]] = route
            new = {**original, "routes": list(routes.values())}
        actions[new["id"]] = new
    sources = list(dict.fromkeys(old["origin"]["sources"] + card["origin"]["sources"]))
    merged = {**old, "version": card["version"], "actions": list(actions.values()),
              "origin": {**old["origin"], "sources": sources}}
    return deepcopy(merged), deepcopy([*previous["receipts"], *receipts])


def stale_apps(library):
    """Supported apps whose card is missing or outdated after an update."""
    return [p.bundle for p in PROVIDERS.values() if not current(library, p)]


def fresh_output(out):
    """Reserve before any app interaction. A previous run is never a scratch directory."""
    folder = Path(out)
    try:
        folder.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        if not folder.is_dir() or folder.is_symlink():
            raise
        folder = Path(tempfile.mkdtemp(prefix="run-", dir=folder))
        print("output", folder, flush=True)
    return folder


def checkpoint(out, card, receipts):
    """Evidence survives an interrupted or unpackageable build: {"card", "receipts"} on disk,
    the same form appatlas.carry reads."""
    out.mkdir(parents=True, exist_ok=True)
    part = out / "partial.json.tmp"
    part.write_text(json.dumps({"card": card, "receipts": receipts}, ensure_ascii=False),
                    encoding="utf-8")
    part.replace(out / "partial.json")


def build(app_bundle, out, library, runs=1, fetch=True, provider=None, log=lambda text: None,
          only=None, incremental=False):
    """Runs the whole loop for one app and installs the resulting card."""
    out = Path(out)
    schema.need(1 <= runs <= 100, "runs must be between 1 and 100")
    protected = ("partial.json", "partial.json.tmp", "report.json", "inventory.json", "card.json")
    if any((out / name).exists() for name in protected) or any(out.glob("*.kbcard")):
        out = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    host = discover.host()
    if host["platform"] != "macos":
        raise schema.CardError("the app robot currently runs on macOS only")
    app, dictionary, listing, gaps = document(app_bundle, host["locale"], out / "cache", fetch)
    if provider is None:
        if app["id"] not in PROVIDERS:
            raise schema.CardError(f"no test-object provider for {app['id']}; "
                                   "documentation was read, nothing can be verified safely")
        provider = PROVIDERS[app["id"]]()
    host.update(version=app["version"], build=app["build"], app_id=app["id"])
    card = {
        "format": schema.FORMAT_2, "id": "macos." + app["id"].lower(), "version": 1,
        "platform": "macos", "app": {"id": app["id"], "name": app["name"]},
        "compat": {"builds": [{"version": app["version"], "build": app["build"]}],
                   "archs": [host["arch"]], "locales": [host["locale"]]},
        "layers": [], "actions": [],
        "origin": {"author": "KiraBridge App Atlas robot",
                   "sources": [s["name"] for s in listing["sources"]] or ["installed bundle"]},
    }
    card["version"] = library.next_version("macos", card["id"])
    previous = active(library, card["id"])
    if previous is None and card["version"] != 1:
        raise schema.CardError("cannot safely identify previous active version")
    if previous and previous["revoked"]:
        raise schema.CardError("active package revoked")
    schema.need(Path(provider.bundle).resolve() == Path(app_bundle).resolve()
                and provider.app_id == app["id"], "provider targets a different app")
    receipts, failed, retained, stop = [], {}, [], None
    host["adapter"] = jxa.fingerprint()
    jxa.launch(provider.bundle)
    used = jxa.adapter_info(provider.bundle)
    used = {**used, "files": used["sha256"], "sha256": fingerprints.execution(provider.bundle)}
    cleanup_error, skipped = None, {}
    try:
        provider.setup()
        plans, skipped = candidates(provider, dictionary, only)
        if only:
            plans = [p for p in plans if p[0]["id"] in only]
            failed.update({key: skipped.get(key, "no candidate") for key in
                           sorted(set(only) - {p[0]["id"] for p in plans})})
        if incremental and previous:
            old = {a["id"]: a for a in previous["card"]["actions"]}
            retained = [a["id"] for a, _, _ in plans if a["id"] in old
                        and a["effect"] == old[a["id"]].get("effect")
                        and proven(previous, a, host)]
            plans = [p for p in plans if p[0]["id"] not in retained]
        for index, (action, prepare, oracle) in enumerate(plans, 1):
            try:
                result, reason = trial(provider, provider.bundle, action, prepare, runs)
            except (OSError, RuntimeError, jxa.Blocked) as exc:
                result, reason = None, f"test preparation failed: {exc}"
            log(f"{index}/{len(plans)} {action['id']}: {reason or 'ok'}")
            if reason:
                failed[action["id"]] = reason
                if result and ("uncertain" in result["cases"].values()
                               or "control object changed" in reason):
                    stop = action["id"]
                    break
                continue
            if result.pop("simulated", False):
                failed[action["id"]] = "simulation"
                continue
            card["actions"].append(action)
            plan = {"action": action["id"], "runs": runs, "negative": "missing object"}
            proof = receipt(card, action, action["routes"][0], host, result, "native", plan,
                            oracle)
            receipts.append({**proof, "adapter": used})
            checkpoint(out, card, receipts)
    except jxa.Uncertain:
        stop = "uncertain provider operation"
    finally:
        try:
            provider.cleanup()
        except (OSError, RuntimeError, jxa.Blocked, jxa.Uncertain) as exc:
            cleanup_error = str(exc) or type(exc).__name__
            log(f"CLEANUP FAILED: {exc}")
    verified = len(card["actions"])
    staged = stop or cleanup_error or ("failed checks" if failed else None)
    if previous and verified:
        try:
            card, receipts = preserve(previous, card, receipts)
        except schema.CardError as exc:
            staged = str(exc)
        if previous.get("trusted"):
            staged = "signed package requires review"
    if only and previous is None:
        staged = staged or "partial build without a base card"
    if previous and verified and not staged:
        candidate = {"card": card, "receipts": receipts}
        if not all(proven(candidate, action, host) for action in card["actions"]):
            staged = "unresolved route in merged candidate"
    coverage = inventory.coverage(listing, card, receipts, host=host)
    report = {"app": app, "verified": verified, "retained": retained,
              "stopped": stop, "staged_only": staged, "installed": False, "out": str(out),
              "failed": failed, "skipped": skipped,
              "gaps": gaps, "cleanup_error": cleanup_error,
              # Kira's path is binding: every missing step is named per function.
              "path_gaps": {f"{step} {pathway.STEPS[step]}": actions for step, actions
                            in sorted(pathway.audit(card, receipts).items())},
              "route_candidates": frameworks.evaluate(app_bundle),
              "inventory": {"total": coverage["total"], "verified": len(coverage["verified"]),
                            "open": coverage["open"]}}
    out.mkdir(parents=True, exist_ok=True)
    if verified:
        data = package.build(card, receipts, (previous or {}).get("icon"))
        with (out / f"{card['id']}-{card['version']}.kbcard").open("xb") as target:
            target.write(data)
        report["package_sha256"] = schema.digest(data)
        if not staged:
            if active(library, card["id"]) != previous:
                report["staged_only"] = "active card changed during trial"
            else:
                library.add(data)
                report["installed"] = True
    for name, value in (("inventory", listing), ("card", card), ("report", report)):
        with (out / f"{name}.json").open("x", encoding="utf-8") as target:
            json.dump(value, target, ensure_ascii=False, indent=2)
    return report
