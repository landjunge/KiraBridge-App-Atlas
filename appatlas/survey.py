"""Read-only discovery. Observations are input to the robot and never executable recipes."""

import json
from pathlib import Path
from xml.etree import ElementTree

from . import discover, frameworks, inventory, jxa, package, robot, schema, surface, walk
from .schema import digest, need


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def windows(path, installation=None):
    """Read Appx package contracts or the file version exposed by App Adapters."""
    path = Path(path)
    if path.suffix.lower() == ".exe":
        need(path.is_file(), "missing executable")
        if installation is not None:
            need(installation.platform == "win32" and Path(installation.path).resolve() == path.resolve()
                 and isinstance(installation.app_id, str) and installation.app_id.strip(),
                 "executable and installed application disagree")
            return ({"id": installation.app_id, "name": installation.name or path.stem,
                     "version": installation.version or "?", "build": installation.build or "?"},
                    [], ["installed identity only, no package contracts or UIA inspection"])
        version = build = "?"
        try:
            from kirabridge_app_adapters.installs import win_install

            install = win_install(path)
            version, build = install.version or "?", install.build or "?"
        except ImportError:
            pass
        return ({"id": path.name.lower(), "name": path.stem, "version": version,
                 "build": build}, [], ["file identity only, no package contracts or UIA inspection"])
    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as exc:
        raise schema.CardError("invalid Appx manifest") from exc
    identity = root.find("{*}Identity")
    need(identity is not None, "missing Appx Identity")
    name = identity.attrib["Name"]
    version = identity.get("Version", "?")
    app = {"id": name, "name": root.findtext("{*}Properties/{*}DisplayName") or name,
           "version": version, "build": "?"}  # package version is not a Windows build
    functions = []
    for application in root.findall(".//{*}Application"):
        identifier = application.attrib["Id"]
        functions.append(discover.function("application", identifier, path.name))
        for child in application.iter():
            kind = child.tag.rsplit("}", 1)[-1]
            if kind in ("Protocol", "FileTypeAssociation", "AppExecutionAlias",
                        "ExecutionAlias", "AppService", "ShareTarget", "FileType"):
                value = child.get("Name") or child.get("Alias") or (child.text or "").strip()
                title = f"{identifier} {kind} {value}".strip()
                functions.append(discover.function("contract", title, path.name, kind))
    return app, [{"sources": [{"kind": "appx", "name": path.name}],
                  "functions": functions}], ["Windows build, installed identity and UIA unverified"]


def dbus(path):
    """Introspection XML supplied by the tester. No connection to a session bus."""
    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as exc:
        raise schema.CardError("invalid D-Bus introspection") from exc
    functions = []
    for interface in root.iter("interface"):
        for member in interface:
            if member.tag not in ("method", "property"):
                continue
            title = interface.attrib["name"] + "." + member.attrib["name"]
            signature = [member.get("access"), member.get("type"),
                         [(a.get("direction", "in"), a.get("type")) for a in member.iter("arg")]]
            functions.append({"id": "dbus." + member.tag + "." + title, "title": title,
                              "detail": signature, "sources": [path.name]})
    return {"sources": [{"kind": "dbus", "name": path.name}], "functions": functions}


def interfaces(platform, app, path, gaps):
    """Use the shared detector when installed. Never inherit its historical verification."""
    try:
        from kirabridge_app_adapters.core import AdapterError
        from kirabridge_app_adapters.installs import Install
        from kirabridge_app_adapters.interfaces import interfaces as detect
    except ImportError:
        gaps.append("App Adapters interface discovery unavailable")
        return []
    system = {"macos": "darwin", "windows": "win32", "linux": "linux"}[platform]
    install = Install(system, app["id"], app["name"], app["version"], app["build"], str(path))
    try:
        return [{"kind": i.kind, "adapter": i.adapter, "state": i.state, "detail": i.detail}
                for i in detect(install)]
    except (OSError, ValueError, RuntimeError, AdapterError) as exc:
        gaps.append("adapter discovery: " + type(exc).__name__)
        return []


def controls(card, surface_id, kind):
    surface.validate(card)
    need((card["flaeche"]["art"], card["flaeche"]["id"]) == (kind, surface_id),
         "surface belongs to another target")
    name = card["id"]
    return {"sources": [{"kind": kind, "name": name}],
            "functions": [{"id": f"control.{name}.{e['id']}", "sources": [name],
                           "title": e["name"] or e["id"], "detail": {
                               "state": card["zustand"], "role": e["art"], "anchor": e["id"],
                               "effect": e["wirkung"], "relative": e["relativ"]}}
                          for e in card["elemente"]]}


def window_anchor(card, anchor, expected, observed):
    """Re-resolve a proposed AX/UIA/AT-SPI anchor. Advisory only, never click here."""
    controls(card, expected["app_id"], "fenster")
    for key in ("app_id", "pid", "window_id", "started"):
        need(expected.get(key) and expected[key] == observed.get(key), "window identity changed")
    need(observed.get("focused") is True and observed.get("dialog") is False,
         "window not focused or obstructed")
    matches = [e for e in card["elemente"] if e["id"] == anchor]
    need(len(matches) == 1 and matches[0]["wirkung"] != "freigabe", "missing or protected anchor")
    hits = [e for e in observed["elements"] if e["id"] == anchor]
    need(len(hits) == 1 and hits[0]["art"] == matches[0]["art"]
         and hits[0]["enabled"] is True, "missing, ambiguous or disabled control")
    return project_relative(observed["bounds"], hits[0]["relativ"])


def project_relative(bounds, relative):
    x, y, w, h = relative
    left, top, width, height = bounds
    need(0 <= x < x + w <= 1 and 0 <= y < y + h <= 1 and width > 0 and height > 0,
         "control outside window")
    return [left + x * width, top + y * height, w * width, h * height]


def desktop(path, *, cache=None, fetch=False, manual=None, maps=(), introspection=None,
            installation=None):
    path = Path(path)
    routes = []
    static_only = False
    if path.suffix == ".app":
        platform = "macos"
        # Legacy apps may each stall Apple's sdef tool for 30 s. During a bulk sweep
        # only use on-disk definitions outside the known test providers. The shared
        # interface detector can also invoke sdef, so skip that path in the same case.
        if installation and installation.app_id not in robot.PROVIDERS:
            from kirabridge_app_adapters import sdef
            static_only = bool(sdef.app_info(path).get("NSAppleScriptEnabled")
                               and not sdef.sdef_file(path))
        if static_only:
            app, parts, gaps = discover.macos_app(path)
            gaps.append("legacy scripting dictionary and shared interfaces need a targeted scan")
        else:
            app, _, listing, gaps = robot.document(path, discover.host()["locale"],
                                                   cache or "out/cache", fetch, allow_missing=True)
            parts = [listing]
        routes = frameworks.evaluate(path)
        schemes = walk.bundle_facts(path).get("schemes", [])
        if schemes:
            source = "CFBundleURLTypes"
            parts.append({"sources": [{"kind": "url_scheme", "name": source}],
                          "functions": [discover.function("scheme", s, source) for s in schemes]})
    elif path.suffix == ".desktop":
        platform = "linux"
        app, parts, gaps = discover.linux_app(path)
        if installation:
            need(installation.app_id == app["id"] and Path(installation.path).resolve() == path,
                 "desktop file and installed package disagree")
            app.update(version=installation.version or "?", build=installation.build or "?")
            if installation.version and installation.build:
                gaps = [g for g in gaps if "package manager" not in g]
        if introspection:
            parts.append(dbus(Path(introspection)))
            gaps.append("D-Bus XML supplied, runtime binding unverified")
    elif path.name.lower() == "appxmanifest.xml" or path.suffix.lower() == ".exe":
        platform = "windows"
        app, parts, gaps = windows(path, installation)
    else:
        raise schema.CardError("expected .app, .desktop, .exe, AppxManifest.xml or site.json")
    need(platform == "linux" or not introspection, "D-Bus input requires Linux")
    if not static_only:
        routes += interfaces(platform, app, path, gaps)
    for path in maps:
        parts.append(controls(read(path), app["id"], "fenster"))
    if manual:
        book = read(manual)
        need(book["app"]["id"] == app["id"] and book["platform"] == platform,
             "handbook belongs to another target")
        # A manual can add observations but may not inject a routable property.
        parts.append({**book, "functions": [{k: v for k, v in f.items() if k != "property"}
                                            for f in book["functions"]]})
    listing = inventory.merge(app, parts)
    if not any(s["kind"] == "handbook" for s in listing["sources"]):
        gaps.append("no handbook coverage")
    return platform, listing, gaps, routes


def alternative_index(items):
    """Only equal contracts enter a comparison. The app binding still needs its own test."""
    index = {}
    for item in items:
        card = item["card"]
        if item.get("revoked") or card["format"] != schema.FORMAT_2:
            continue
        for a in card["actions"]:
            key = contract(card, a)
            index.setdefault(key, []).extend(
                f"{card['id']}/{a['id']}/{r['id']}" for r in a["routes"])
    return index


def file_roles(params):
    """Only unambiguous pairs. Never swap two inputs or confuse a folder with a file."""
    roles = {"input_file": "source", "output_file": "target"}
    if len(params) == 2 and {p["type"] for p in params.values()} == roles.keys():
        return {k: roles[v["type"]] for k, v in params.items()}
    return {k: k for k in params}


def contract(card, action):
    params = action["params"]
    roles = file_roles(params)
    return digest([card["platform"], action.get("capability"), action.get("effect"),
                   {roles[k]: v for k, v in params.items()}, action.get("on_existing")])


def bridge_index(data):
    """Only public routing metadata from appcard.find. Absence in a page proves nothing."""
    return {(r["card_id"], r["action_id"]): {
        "status": r.get("status"), "available": r.get("available"),
        "parameters": sorted(r.get("parameters", []))}
        for r in data["results"]}


def finish(platform, identity, rows, previous=None):
    """Produce a bounded, deterministic work list, including transitive dependants."""
    target = {"platform": platform, "id": identity}
    if previous is not None:
        need(previous["format"] == "kb-survey/1" and previous["target"] == target,
             "previous survey belongs to another target")
    old = {r["key"]: r for r in (previous or {}).get("rows", [])}
    keys = {r["key"] for r in rows}
    need(len(keys) == len(rows), "ambiguous function or route keys")
    changed = {}
    for row in rows:
        key = row["key"]
        before = old.get(key)
        if before is None:
            changed[key] = ["new"]
        else:
            reasons = [k for k in sorted(row["pins"].keys() | before["pins"].keys())
                       if row["pins"].get(k) != before["pins"].get(k)]
            if reasons:
                changed[key] = reasons
    removed = sorted(old.keys() - keys)
    dirty = set(changed) | set(removed)
    while dirty:
        more = {}
        for row in rows:
            deps = set(row.get("depends_on", [])) & dirty
            if deps and row["key"] not in changed:
                more[row["key"]] = ["dependency:" + d for d in sorted(deps)]
        dirty = set(more)
        changed.update(more)
    for row in rows:
        row["change"] = changed.get(row["key"], [])
    return {"format": "kb-survey/1", "target": target, "new_trials": 0,
            "changed": sorted(changed), "removed": removed,
            "recheck": [r["key"] for r in rows if r["change"] and
                        (previous is not None or r["needs_work"])],
            "open": [r["key"] for r in rows if r["needs_work"]],
            "rows": sorted(rows, key=lambda r: r["key"])}


def adapter_code(name):
    from . import logic, logic_adapter, notes_adapter, photokit, safari_adapter, winapps
    from .winapps import files

    for module in (winapps, files):
        if name in module.SCRIPTS:
            return module.fingerprint(name)
    module = {"macos.logic": logic, "macos.logic.live": logic_adapter, "macos.notes": notes_adapter,
              "macos.safari": safari_adapter, "macos.photos": photokit}.get(name)
    return module.fingerprint() if module else None


def route_row(item, action, route, host, alternatives, bridge, plans):
    from . import execpath, pathway, search, status

    card = item["card"]
    key = f"{card['id']}/{action['id']}/{route['id']}"
    aid = action["id"]
    details = bridge.get((card["id"], aid))
    plan = plans.get(aid)
    code = execpath.fingerprint(route["kind"], *status.apple_app(card, route))
    adapter = route.get("adapter")
    installed = host.get("adapter") if route["kind"] == "apple_event" else None
    if adapter:
        installed = adapter_code(adapter)
        host = {**host, "adapters": {adapter: installed}}
    action_digest = schema.action_digest(card, action, route)
    receipts = [r for r in item["receipts"] if isinstance(r, dict)
                and (r.get("action"), r.get("route")) == (aid, route["id"])]
    eligible = [r for r in receipts if r.get("oracle") and r.get("plan_sha256")
                and (plan is None or r["plan_sha256"] == digest(plan))]
    # Missing plan metadata can exclude a positive receipt, never erase a
    # later failure for the very same implementation and host.
    history = [r for r in receipts if r in eligible or not status.passes(
        r, card, action, route, host, r.get("mode"), once=True)]
    state = status.route_status(card, action, route, history, host,
                                revoked=item.get("revoked", False), trusted=item.get("trusted", False))
    best = status.matching(card, action, route, history, host) if state in pathway.PROVEN else []
    if best and best[0].get("carried"):
        state = "carried"
    issues = []
    if state not in pathway.PROVEN or state == "carried":
        issues.append(state)
    if not receipts:
        issues.append("missing receipt")
    elif not eligible:
        issues.append("missing oracle or changed plan")
    elif all(r.get("digest") != action_digest for r in eligible):
        issues.append("changed action")
    elif card["format"] == schema.FORMAT_2 and all(
            not status.covers(r, "path", code) for r in eligible):
        issues.append("execution path changed")
    if details and (details["available"] is False or details["parameters"] != sorted(action["params"])):
        issues.append("bridge contract or availability")
    if best and best[0].get("ack_reliable") is not True:
        issues.append("unreliable acknowledgement")
    one = {**action, "routes": [route]}
    if pathway.resolvable(card, one):
        issues.append("target resolution")
    if not pathway.checkable(card, one):
        issues.append("result readback")
    dependencies = []
    companion = pathway.companion(card, route)
    if companion:
        dependencies.append(f"{card['id']}/{companion[0]['id']}/{companion[1]['id']}")
    for name, spec in action["params"].items():
        if spec["type"] == "app_object":
            source = search.target(card["app"]["id"], route, name).get("from_action")
            dependencies += [f"{card['id']}/{source}/{r['id']}" for a in card["actions"]
                             if a["id"] == source for r in a["routes"]]
    permissions = (None if adapter and adapter not in search.BACKEND
                   else search.permissions(card, route))
    peers = sorted(set(alternatives.get(contract(card, action), [])) - {key})
    return {"key": key, "title": action["title"], "requires": permissions,
            "platform": card["platform"], "app_id": card["app"]["id"],
            "on_existing": action.get("on_existing"),
            "capability": action.get("capability"),
            "effect": action.get("effect"), "params": action["params"], "way": route,
            "state": state, "issues": issues, "needs_work": bool(issues), "bridge": details,
            "alternatives_to_test": peers,
            "depends_on": sorted(set(dependencies)),
            "evidence": [{"sha256": digest(r), "utc": r.get("utc"), "mode": r.get("mode"),
                          "oracle": r.get("oracle"), "carried": bool(r.get("carried")),
                          "matches": r in best} for r in receipts],
            "pins": {"definition": action_digest, "effect": action.get("effect"), "path": code,
                     "layer": digest([x for x in card["layers"] if x["id"] == action.get("layer")]),
                     "host": digest([host, card["compat"]]), "adapter": installed,
                     "plan": digest(plan), "bridge": digest(details),
                     "dependencies": digest(sorted(dependencies)), "alternatives": digest(peers),
                     "evidence": digest(sorted(digest(r) for r in receipts)),
                     "revoked": bool(item.get("revoked"))}}


def desktop_report(platform, listing, gaps, routes, items, *, previous=None, bridge=None,
                   plans=None, archive=False, alternatives=None):
    from . import status

    app = listing["app"]
    target = discover.host()
    host = {**target, "app_id": app["id"], "version": app["version"], "build": app["build"],
            "adapter": jxa.fingerprint() if platform == "macos" else None}
    if archive:
        host["version"] = host["build"] = "?"
    selected = [i for i in items if i["card"]["platform"] == platform
                and i["card"]["app"]["id"] == app["id"]]
    cards = [i["card"] for i in selected]
    if alternatives is None:
        alternatives = alternative_index(items)
    rows = [route_row(i, a, r, host, alternatives, bridge or {}, (plans or {}).get(i["card"]["id"], {}))
            for i in selected for a in i["card"]["actions"] for r in a["routes"]]
    functions = inventory.gaps_by_source(listing, cards)
    by_id = {f["id"]: f for f in listing["functions"]}
    direct = {"macos": "AX", "windows": "UIA", "linux": "AT-SPI"}[platform]
    mapped_rows = {}
    for row in rows:
        mapped_rows.setdefault(row["key"].rsplit("/", 1)[0], []).append(row)
    for f in functions:
        info = by_id[f["function"]]
        matching = [r for k in f["mapped"] for r in mapped_rows.get(k, [])]
        f["state"] = ("supported" if any(r["state"] in status.ORDER[5:] for r in matching)
                      else "mapped" if matching else "review" if f["review"] else "discovered")
        f["detail"] = info.get("detail")
        if matching:
            for r in matching:
                r["pins"]["source"] = digest(info)
        else:
            prefix = f["function"].split(".")[0]
            way = {"intent": "App Intents", "script": "Apple Events", "get": "Apple Events",
                   "set": "Apple Events", "scheme": "URL scheme", "launcher": "Desktop Action",
                   "dbus": "D-Bus", "contract": "Appx", "control": direct,
                   "document": "Launch Services", "activity": "NSUserActivity",
                   "service": "Services", "mime": "desktop association"}.get(prefix)
            f["next"] = {"resolve": "unique app and owned target", "try": way or "public API",
                         "fallback": direct, "check": "separate readback and unchanged control",
                         "blocker": "review possible match" if f["review"] else "no bound scenario"}
            # A static, typed /2 proposal is useful even without an executable provider.
            # Only actual dictionary terms may generate a route, never untrusted manual prose.
            prop = info.get("property")
            if (platform == "macos" and prop and prop["command"] == "get"
                    and "scripting dictionary" in info["sources"]
                    and all(schema.TERM.fullmatch(prop[k]) for k in ("class", "property"))):
                draft = robot.action_for(f["function"], prop, {"object": {"type": "app_object"}},
                                         "read")
                try:
                    schema.ident(draft["id"], "draft")
                    schema.validate_action(draft, set(), True)
                except schema.CardError:
                    pass
                else:
                    f["draft"] = draft
                    f["next"]["blocker"] = "object binding and independent expectation required"
            rows.append({"key": "discover/" + f["function"], "state": f["state"],
                         "needs_work": True, "pins": {"source": digest(info), "app": digest(app)}})
    if not functions:
        rows.append({"key": "inventory/no_documented_functions", "state": "unknown",
                     "needs_work": True, "issues": sorted(set(gaps)),
                     "pins": {"app": digest(app), "interfaces": digest(routes),
                              "sources": digest(listing["sources"])}})
    return {**finish(platform, app["id"], rows, previous), "app": app, "host": target,
            "sources": listing["sources"], "interfaces": routes, "gaps": sorted(set(gaps)),
            "packages": [{"id": i["card"]["id"], "sha256": i["sha256"]} for i in selected],
            "counts": {"documented": len(functions), "registered": sum(len(c["actions"]) for c in cards),
                       "mapped": sum(bool(f["mapped"]) for f in functions),
                       "drafts": sum("draft" in f for f in functions),
                       "with_current_receipt": sum(f["state"] == "supported" for f in functions),
                       "complete_inventory": None}, "functions": functions}


def web_report(loaded, previous=None):
    """Check stored flows and discover unbound controls without navigating or contacting a site."""
    from . import site

    profile, maps = loaded["site"], loaded["karten"]
    report = site.report(loaded)
    states = {s["id"]: s for s in profile["zustaende"]}
    faults = {s["zustand"]: s["fehler"] for s in report["zustaende"]}
    rows, unused = [], []
    for state in states.values():
        card = maps.get(state["karte"])
        bound = set()
        if card:
            entries = controls(card, profile["host"], "website")
            for pattern in state["anker"].values():
                match = site.one(pattern, card["elemente"])
                if isinstance(match, dict):
                    bound.add(match["id"])
            unused += [f for f in entries["functions"] if f["detail"]["anchor"] not in bound]
        rows.append({"key": "state/" + state["id"], "needs_work": bool(faults[state["id"]]),
                     "issues": faults[state["id"]], "pins": {"state": digest(state),
                         "surface": digest(card["elemente"] if card else None)}})
    for f in profile["funktionen"]:
        standing = site.standing(profile, f, loaded["belege"])
        dependencies = ["state/" + s for s in f["zustaende"]]
        issues = [e for s in f["zustaende"] for e in faults[s]] + standing["gescheitert"]
        proofs = [digest(p) for p in loaded["belege"] if p["funktion"] == f["id"]]
        rows.append({"key": "flow/" + f["id"], "title": f["titel"], "effect": f["wirkung"],
                     "way": f["ablauf"], "recorded": standing, "evidence": sorted(proofs),
                     "needs_work": bool(issues) or standing["stufe"] != "chatgpt",
                     "issues": issues, "depends_on": dependencies, "probe": f["probe"],
                     "pins": {"definition": site.function_digest(profile, f),
                              "probe": digest(f["probe"]), "rules": digest(profile["regeln"]),
                              "access": digest(profile["zugang"]), "evidence": digest(sorted(proofs))}})
    return {**finish("web", profile["id"], rows, previous), "host": profile["host"],
            "access": profile["zugang"], "rules": profile["regeln"], "unbound_controls": unused,
            "counts": {"flows": len(profile["funktionen"]), "states": len(states),
                       "unbound_controls": len(unused), "complete_inventory": None}}


def current_packages(items):
    """Keep earlier versions visible in the audit without duplicating live route keys."""
    versions = {}
    for item in items:
        card = item["card"]
        group = versions.setdefault(card["id"], {})
        need(card["version"] not in group, "duplicate card version")
        group[card["version"]] = item
    active, history = [], []
    for group in versions.values():
        latest = max(group)
        active.append(group[latest])
        for version in sorted(group.keys() - {latest}):
            old = group[version]
            history.append({"id": old["card"]["id"], "version": version,
                            "sha256": old["sha256"], "receipts": len(old["receipts"])})
    return active, history


def scan(path, dist, previous=None, bridge=None, plans=None, *, catalog=None,
         alternatives=None, **options):
    from . import site

    path = Path(path).resolve()
    if path.name == "site.json":
        return web_report(site.load(path.parent.name, path.parent.parent), previous)
    archive = path.suffix == ".kbcard"
    if archive:
        item = package.read(path)
        card = item["card"]
        platform = card["platform"]
        listing = inventory.merge({**card["app"], "version": "?", "build": "?"}, [])
        gaps, routes = ["archive only, installed build and interface inventory unknown"], []
    else:
        platform, listing, gaps, routes = desktop(path, **options)
    folder = Path(dist)
    items = catalog if catalog is not None else walk.cards_in(
        folder / platform if (folder / platform).is_dir() else folder)
    if catalog is None:
        items, _ = current_packages(items)
    if archive:
        items = [i for i in items if i["card"]["id"] != card["id"]] + [item]
        alternatives = None
    return desktop_report(platform, listing, gaps, routes, items, previous=previous, archive=archive,
                          bridge=bridge, plans=plans, alternatives=alternatives)


def audit(dist, websites, previous=None, *, catalog=None):
    """Inspect every package, route and stored site. No assumption of an installed app."""
    from . import site, status

    rows, errors, items = [], [], []
    counts = dict(packages=0, actions=0, receipts=0, routes=0, websites=0, flows=0)
    for system in schema.PLATFORMS:
        folder = dist / system
        if not folder.is_dir():
            continue
        sums = folder / "SHA256SUMS"
        sums = (dict(line.split("  ", 1)[::-1] for line in sums.read_text("utf-8").splitlines()
                     if line) if sums.is_file() else {})
        for path in sorted(folder.glob("*.kbcard")):
            sha = sums.pop(path.name, None)
            try:
                item = package.read(path)
                need(sha == item["sha256"], "checksum missing or different")
                need(item["card"]["platform"] == system, "platform mismatch")
                items.append(item)
            except (OSError, schema.CardError) as exc:
                errors.append({"file": path.name, "reason": str(exc)})
        errors.extend({"file": name, "reason": "missing package"} for name in sorted(sums))
    items, history = current_packages(items)
    if catalog is not None:
        catalog.extend(items)
    index = alternative_index(items)
    for item in items:
        card = item["card"]
        counts["packages"] += 1
        counts["receipts"] += len(item["receipts"])
        counts["actions"] += len(card["actions"])
        for action in card["actions"]:
            for route in action["routes"]:
                counts["routes"] += 1
                hosts = [{**build, "app_id": card["app"]["id"], "platform": card["platform"],
                          "arch": arch, "locale": lang} for build in card["compat"]["builds"]
                         for arch in card["compat"]["archs"] for lang in card["compat"]["locales"]]
                if route["kind"] == "apple_event":
                    for host in hosts:
                        host["adapter"] = jxa.fingerprint()
                options = [route_row(item, action, route, host, index, {}, {}) for host in hosts]
                row = max(options, key=lambda x: status.ORDER.index(x["state"]))
                row["scope"] = "archive_only"
                if route["kind"] == "apple_event" and not hosts[0]["adapter"]:
                    row["issues"].append("missing App Adapters")
                rows.append(row)
    for file in sorted(websites.glob("*/site.json")):
        try:
            loaded = site.load(file.parent.name, websites)
            web = web_report(loaded)
            counts["websites"] += 1
            counts["flows"] += web["counts"]["flows"]
            prefix = "web/" + loaded["site"]["id"] + "/"
            for row in web["rows"]:
                rows.append({**row, "key": prefix + row["key"],
                             "depends_on": [prefix + k for k in row.get("depends_on", [])]})
        except (OSError, ValueError, KeyError) as exc:
            errors.append({"file": file.parent.name, "reason": str(exc)})
    need(rows or errors, "no packages or profiles found")
    return {**finish("atlas", "archive", rows, previous), "counts": counts, "errors": errors,
            "history": history, "packages": {i["card"]["id"]: i["sha256"] for i in items}}
