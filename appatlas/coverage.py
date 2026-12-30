"""Audit published cards and discovery without running an application or changing trust."""

import math
from collections import Counter, defaultdict

from . import evolution, jxa, refinement, schema, search, status, survey
from .contracts import catalog
from .schema import digest, need


def inventory(root, released):
    """Compare by key AND contents. A draft can already have a released counterpart."""
    result = {}
    groups = {
        "source": [root / "cards" / p for p in schema.PLATFORMS],
        "draft": [root / "drafts", root / "cards/drafts"],
        "partial": [root / "cards/drafts"],
    }
    for kind, folders in groups.items():
        name = "partial.json" if kind == "partial" else "card.json"
        files = sorted(p for folder in folders for p in folder.rglob(name))
        formats, identical, different, absent = Counter(), [], [], []
        for path in files:
            candidate = survey.read(path)
            card = schema.validate(candidate["card"] if kind == "partial" else candidate)
            formats[card["format"]] += 1
            for action in card["actions"]:
                key = card["id"] + "/" + action["id"]
                if key not in released:
                    absent.append(key)
                elif released[key] == action:
                    identical.append(key)
                else:
                    different.append(key)
        result[kind] = {"manifests": dict(formats), "actions": len(identical + different + absent),
                        "same_action": len(identical), "different": sorted(different),
                        "outside_release": sorted(absent)}
    result["separate_synth_profiles"] = dict(Counter(
        p.parent.name for p in sorted((root / "cards/synths").rglob("*.json"))
        if p.name != "index.json" and survey.read(p).get("schema") == "kb-synthcard/1"))
    return result


def check_index(folder, cards):
    """Verify both the files and their index. No rebuilding in the user's directory."""
    expected = search.files(folder, cards)
    actual = {f.name: f.read_bytes() for f in (folder / "search").glob("*.json")}
    need(actual == expected, "stale or incomplete search index: " + folder.name)
    return digest(actual["index.json"])


def check_entry(card, doc, contract):
    meta, action = doc["entry"], doc["action"]
    key = card["id"] + "/" + action["id"]
    need(meta.get("digest") in {schema.action_digest(card, action, r) for r in action["routes"]},
         "missing or foreign metadata: " + key)
    need(meta["result"] == {k: contract["result"][k] for k in ("kind", "value_type")},
         "search result mismatch: " + key)
    need(set(action["params"]) == {p["name"] for p in meta["params"]}, "missing parameter: " + key)
    for lang in ("de", "en"):
        need(all(meta[k].get(lang) for k in ("title", "description", "keywords")),
             "incomplete discovery: " + key)


def evidence(pairs, adapter):
    facts, missing, modes = Counter(), defaultdict(list), Counter()
    for items in pairs.values():
        for item, docs in items:
            card, receipts = item["card"], item["receipts"]
            stale = set(status.missing_evidence(card, receipts))
            for doc in docs:
                action = doc["action"]
                key = card["id"] + "/" + action["id"]
                if adapter is None and any(r["kind"] == "apple_event" for r in action["routes"]):
                    missing["adapter_unavailable"].append(key)
                elif action["id"] in stale:
                    missing["no_current_native_match"].append(key)
                digests = {schema.action_digest(card, action, route) for route in action["routes"]}
                if not any(r.get("digest") in digests and r.get("mode") == "native" for r in receipts):
                    missing["no_archived_native_receipt"].append(key)
            for r in receipts:
                key = card["id"] + "/" + r["action"]
                modes[r["mode"]] += 1
                facts["carried"] += bool(r.get("carried"))
                facts["single_run"] += r.get("runs") == 1
                facts["at_least_three_variants"] += r.get("variants", 0) >= status.MIN_VARIANTS
                facts["at_least_five_runs"] += r.get("runs", 0) >= status.MIN_REPEATS
                for field in ("path", "plan_sha256"):
                    if not r.get(field):
                        missing[field].append(key)
                if type(r.get("variants")) is not int or r["variants"] < 1:
                    missing["variants"].append(key)
                for field in ("cold_ms", "p50_ms", "p95_ms"):
                    value = (r.get("metrics") or {}).get(field)
                    if type(value) not in (int, float) or not 0 <= value < math.inf:
                        missing[field].append(key)
    return {"adapter_files": adapter, "mode": dict(modes), "receipts": dict(facts),
            "missing": {g: sorted(keys) for g, keys in sorted(missing.items())}}


def check_pair(root, rows, pairs, offered):
    from kirabridge.appcards import advice
    from kirabridge.browser.cards import described

    need(catalog.web_steps(root / "sites", described) == catalog._load("web_steps"),
         "web step metadata differs from paired source")
    indexes = evolution.index(pairs, offered, {})
    bindings = {}

    def check(key, **data):
        projected = advice.project({}, **data).get("advice", {})
        need(key not in bindings and projected.get("contract") == rows[key]["contract"]
             and projected.get("binding") == rows[key]["binding"], "projection mismatch: " + key)
        bindings[key] = projected["binding"]

    for system in pairs:
        for item, doc, _ in indexes[system].rows:
            check(item["card"]["id"] + "/" + doc["action"]["id"], item=item, doc=doc)
    for entry in indexes["web"]:
        check(entry["website"] + "/" + entry["id"], entry=entry)
    need(bindings.keys() == rows.keys(), "retrieval inventory differs")
    return indexes


def lookup(indexes, system, app, query):
    index = indexes[system]
    hits, _ = index.matches(query, app, None, None)
    if not hits:
        return None
    item, doc, _ = index.rows[hits[0][1]]
    return item["card"]["id"] + "/" + doc["action"]["id"]


def regression(root, previous, rows, indexes):
    """Untimed assertions on affected targets and existing no-match controls."""
    old, pairs, offered, _ = evolution.corpus(previous, root / "sites")
    need(old.keys() == rows.keys() and all(
        r["source"].get("package") == old[k]["source"].get("package") for k, r in rows.items()
    ), "comparison needs the same packages")
    before = evolution.index(pairs, offered, {})
    changes = {key: r for key, r in rows.items() if r["contract"].get("lookup")}
    scope = {k.split("/")[0] for k in changes}
    scope.update(i["card"]["id"] for i, _ in pairs.get("windows", []))
    controls, misses, phrases = Counter(), [], {}
    for key, row in changes.items():
        app = key.split("/")[0]
        hits = {}
        for lang, query in row["contract"]["lookup"].items():
            hits[lang] = [lookup(index, row["platform"], app, query) == key
                          for index in (before, indexes)]
        need(all(new for _, new in hits.values()), "lookup misses its target: " + key)
        phrases[key] = hits
    for path in sorted((root / "evidence").glob("search-*.json")):
        for number, case in enumerate(survey.read(path), 1):
            system, wanted = case["platform"], case["expected"]
            if system not in pairs or (wanted and not any(k.split("/")[0] in scope for k in wanted)):
                continue
            hits = [lookup(index, system, case.get("app"), case["query"]) for index in (before, indexes)]
            good = [hit in wanted if wanted else hit is None for hit in hits]
            kind = "positive" if wanted else "negative"
            controls[kind] += 1
            controls[kind + "_before"] += good[0]
            controls[kind + "_after"] += good[1]
            need(not good[0] or good[1], f"lookup regression: {path.name} #{number}")
            if not good[1]:
                misses.append({"file": path.name, "case": number, "expected": wanted})
    need(controls["negative"] > 0 and controls["positive"] > 0, "missing controls")
    for key, hits in phrases.items():
        need(any(not prior and current for prior, current in hits.values()),
             "no lookup gain for " + key)
    return {"existing_cases": dict(controls), "remaining_misses": misses,
            "lookup_terms_before_after": phrases}


def report(root, *, paired=False, previous=None):
    need(paired or previous is None, "--previous-dist requires --paired")
    dist = root / "dist"
    need(dist.is_dir() and (root / "sites").is_dir(), "expected public dist and sites")
    rows, pairs, offered, _ = evolution.corpus(dist, root / "sites", descriptions_only=not paired)
    need(catalog.outputs(dist / "macos", search.load_plans(root / "cards")) == catalog._load("outputs"),
         "stale file check catalog")
    indexes, released, details, gaps = {}, {}, {}, defaultdict(list)
    for system in schema.PLATFORMS:
        items = pairs.get(system, [])
        if items or (dist / system / "search").exists():
            indexes[system] = check_index(dist / system, root / "cards")
        for item, docs in items:
            card = item["card"]
            need(card["format"] == schema.FORMAT_2, "legacy manifest: " + card["id"])
            for doc in docs:
                key = card["id"] + "/" + doc["action"]["id"]
                released[key] = doc["action"]
                check_entry(card, doc, rows[key]["contract"])
    for system in (*schema.PLATFORMS, "web"):
        contracts = {k: r["contract"] for k, r in rows.items() if r["platform"] == system}
        details[system] = {
            "packages_or_profiles": (len({e["website"] for e in offered}) if system == "web"
                                     else len(pairs.get(system, []))),
            "actions": len(contracts),
            "without_contract_gaps": sum(not c["gaps"] for c in contracts.values()),
            "open_result_types": sum(bool({"result.kind", "result.value_type"} & set(c["gaps"]))
                                     for c in contracts.values()),
        }
        for key, c in contracts.items():
            for gap in c["gaps"]:
                gaps[gap].append(key)
    actions = list(released.values())
    params = [p for a in actions for p in a["params"].values()]
    rules = [r["contract"]["verification"]["output_plan"] for r in rows.values()
             if "output_plan" in r["contract"]["verification"]]
    data = {
        "format": "kb-contract-coverage/1", "contract": refinement.FORMAT,
        "scope": "public_archive_only", "new_execution_evidence": 0, "coverage": details,
        "desktop": {
            "manifest": schema.FORMAT_2, "actions": len(actions),
            "capability_and_effect": sum(bool(a.get("capability") and a.get("effect")) for a in actions),
            "output_conflict_policy": sum("on_existing" in a for a in actions),
            "file_parameters_with_kind": sum(p["type"] in {"input_file", "output_file"} and
                                             bool(p.get("kind")) for p in params),
            "actions_with_output_plan": len(rules),
            "distinct_output_plans": len({r["plan_sha256"] for r in rules}),
            "specific_results": {k: r["contract"]["result"] for k, r in sorted(rows.items())
                                 if r["contract"]["result"].get("source")},
        },
        "contract_gaps": {g: sorted(keys) for g, keys in sorted(gaps.items())},
        "evidence": evidence(pairs, jxa.fingerprint()),
        "website_levels": dict(sorted(Counter(e["geprueft"] for e in offered).items())),
        "website_drafts": sorted(e["website"] + "/" + e["id"] for e in offered
                                 if e["geprueft"] == "entwurf"),
        "web_steps": len({s for e in offered for s in e["ablauf"]}),
        "outside_index": inventory(root, released),
        "index_sha256": indexes,
        "bindings_sha256": digest({k: r["binding"] for k, r in rows.items()}),
        "paired_projections_checked": 0,
    }
    if paired:
        actual = check_pair(root, rows, pairs, offered)
        data["paired_projections_checked"] = len(rows)
        if previous is not None:
            data["discovery"] = regression(root, previous, rows, actual)
    return data
