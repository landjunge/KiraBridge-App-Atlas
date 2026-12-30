"""Replay labeled examples against the real, isolated KiraBridge discovery indexes."""

import math
import statistics
import tempfile
import time
from collections import Counter
from pathlib import Path

from . import competition, package, refinement, schema, site, survey
from .schema import digest, need

VERSION = "kb-learning-cycle/1"


def corpus(dist, sites, *, descriptions_only=False):
    if descriptions_only:
        from . import search
    else:
        from kirabridge.appcards import search

    rows, pairs, offered, probes = {}, {}, [], []
    for system in schema.PLATFORMS:
        folder = dist / system
        if not folder.is_dir():
            continue
        sums = {}
        if (folder / "SHA256SUMS").is_file():
            for line in (folder / "SHA256SUMS").read_text("utf-8").splitlines():
                sha, name = line.split("  ", 1)
                need(name not in sums, "duplicate checksum")
                sums[name] = sha
        latest = {}
        for path in sorted(folder.glob("*.kbcard")):
            item = package.read(path)
            card = item["card"]
            need(
                sums.pop(path.name, None) == item["sha256"] and card["platform"] == system,
                "missing checksum, wrong platform or changed package",
            )
            old = latest.get(card["id"])
            need(not old or old[1]["card"]["version"] != card["version"], "duplicate version")
            if not old or old[1]["card"]["version"] < card["version"]:
                latest[card["id"]] = path, item
        need(not sums, "missing packages")
        pairs[system] = []
        for path, item in latest.values():
            card = item["card"]
            companion = folder / "search" / (path.stem + ".json")
            data = survey.read(companion) if companion.is_file() else {}
            if data:
                need(
                    data["format"] == search.FORMAT
                    and data["card"]["package_sha256"] == item["sha256"],
                    "stale search companion",
                )
            if descriptions_only:
                meta = {a["id"]: a for a in data.get("actions", [])}
            else:
                meta = search.enrichment(card, data)
            docs = []
            for action in card["actions"]:
                entry = meta.get(action["id"], {})
                doc = ({"action": action, "entry": entry, "title": entry.get("title", {})}
                       if descriptions_only else search.document(card, action, entry))
                docs.append(doc)
                row = refinement.desktop(item, doc)
                key = row["key"]
                need(key not in rows, "duplicate action")
                rows[key] = row
                for title in dict.fromkeys(doc["title"].values()):
                    probes.append(
                        {"platform": system, "query": title, "app": card["id"], "expected": [key]}
                    )
            pairs[system].append((item, docs))
    for path in sorted(sites.glob("*/site.json")):
        loaded = site.load(path.parent.name, sites)
        data = site.export(loaded)
        for f, source in zip(data["funktionen"], loaded["site"]["funktionen"], strict=True):
            entry = {
                **f,
                "website": data["website"],
                "seite": data["name"],
                "rubrik": data["rubrik"],
            }
            offered.append(entry)
            row = refinement.website(entry)
            key = row["key"]
            need(key not in rows, "duplicate function")
            rows[key] = row
            for sentence in source["probe"]["auftraege"] or list(f["titel"].values()):
                probes.append(
                    {
                        "platform": "web",
                        "query": sentence,
                        "app": data["website"],
                        "expected": [key],
                    }
                )
    need(rows, "no cards or profiles")
    return rows, pairs, offered, probes


def index(pairs, offered, changes):
    from kirabridge.appcards import advice, search
    from kirabridge.browser import finding

    # Exercise the actual on-disk importer too, in an isolated, throw-away store.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        competition.write(root, "evolution.json", {"format": refinement.INDEX, "changes": changes})
        stamp = advice.stamp(root)
        need(
            advice.read(stamp) == changes and advice.implementation() is refinement,
            "matching KiraBridge/Atlas discovery modules required",
        )
        return {
            "web": finding.Catalog(offered, changes=changes),
            **{os: search.Catalog(cards, stamp).lookup for os, cards in pairs.items()},
        }


def evaluate(indexes, cases):
    from kirabridge.browser import finding

    results = []
    for case in cases:
        platform, query, app = case["platform"], case["query"], case.get("app")
        lookup = indexes[platform]
        start = time.perf_counter_ns()
        if platform == "web":
            found = finding.find(f"{app} {query}" if app else query, offered=lookup)
            actual = [h["website"] + "/" + h["id"] for h in found]
        else:
            hits, _ = lookup.matches(query, app, None, None)
            actual = []
            for _, number, _ in hits[:3]:
                item, doc, _ = lookup.rows[number]
                actual.append(item["card"]["id"] + "/" + doc["action"]["id"])
        ms = (time.perf_counter_ns() - start) / 1e6
        rank = next((i + 1 for i, key in enumerate(actual) if key in case["expected"]), 0)
        # No query is copied to the report. Refer to the numbered public test specification.
        results.append({"rank": rank, "actual": actual, "ms": round(ms, 4)})
    return results


def statistics_for(cases, results):
    pos = [r for c, r in zip(cases, results, strict=True) if c["expected"]]
    neg = [r for c, r in zip(cases, results, strict=True) if not c["expected"]]
    times = sorted(r["ms"] for r in results)
    return {
        "positive": len(pos),
        "top1": sum(r["rank"] == 1 for r in pos),
        "top3": sum(bool(r["rank"]) for r in pos),
        "negative": len(neg),
        "abstained": sum(not r["actual"] for r in neg),
        "p50_ms": statistics.median(times) if times else None,
        "p95_ms": times[math.ceil(0.95 * len(times)) - 1] if times else None,
    }


def utility(case, result):
    if not case["expected"]:
        return int(not result["actual"])
    return 4 - result["rank"] if result["rank"] else -int(bool(result["actual"]))


def contenders(rows, cases, before):
    """Only a labeled miss can teach words. Never collect arbitrary queries."""
    from kirabridge.appcards.search import tokens

    changes = {}
    for c, r in zip(cases, before, strict=True):
        if len(c["expected"]) != 1 or r["rank"] == 1:
            continue
        key = c["expected"][0]
        row = rows[key]
        terms = {
            label
            for label in refinement.vocabulary(row)
            if set(tokens(label)) and set(tokens(label)) <= set(tokens(c["query"]))
        }
        if terms:
            changes.setdefault(key, set()).update(terms)
    return {
        k: {"binding": rows[k]["binding"], "terms": sorted(terms), "warnings": []}
        for k, terms in changes.items()
    }


def gate(changes, cases, before, after):
    """No known regression. Every new target must improve on its own user case."""
    gains, losses = set(), []
    for i, (c, a, b) in enumerate(zip(cases, before, after, strict=True)):
        if utility(c, b) < utility(c, a):
            losses.append(i)
        elif utility(c, b) > utility(c, a) and b["rank"] == 1:
            gains.add(b["actual"][0])
    return set(changes) & gains, losses


def reindex(rows, pairs, offered, probes, cases, prior=None):
    for c in cases:
        need(
            c["platform"] in (*schema.PLATFORMS, "web")
            and isinstance(c["query"], str)
            and c["query"].strip()
            and isinstance(c["expected"], list)
            and all(rows.get(k, {}).get("platform") == c["platform"] for k in c["expected"]),
            "case references missing or wrong-platform target",
        )
    combined = cases + probes
    base = index(pairs, offered, {})
    before = evaluate(base, combined)
    count = len(cases)
    previous_terms = {
        k: {"binding": r["binding"], "terms": r["search"]["terms"], "warnings": []}
        for k, r in (prior or {}).get("rows", {}).items()
        if k in rows and r["binding"] == rows[k]["binding"] and r["search"]["terms"]
    }
    incumbent = (
        evaluate(index(pairs, offered, previous_terms), combined) if previous_terms else before
    )
    # Rank against both the base and the previous discovery delta on this precise corpus.
    proposed = contenders(rows, cases, before[:count])
    approved = dict(proposed)
    rejected = []
    while approved:
        after = evaluate(index(pairs, offered, approved), combined)
        gains, losses = gate(approved, combined, before, after)
        # Improvements on generated titles alone never qualify.
        earned, _ = gate(approved, cases, before[:count], after[:count])
        bad = {k for i in losses for k in after[i]["actual"] if k in approved}
        keep = (gains & earned) - bad
        if not losses and keep == set(approved):
            break
        if keep == set(approved):
            keep.clear()  # indirect regressions (e.g. IDF) must not slip through
        rejected.append({"withdrawn": sorted(set(approved) - keep), "regressions": losses})
        approved = {k: v for k, v in approved.items() if k in keep}
    else:
        after = before
    _, regressions = gate(approved, combined, incumbent, after)
    if regressions:
        _, previous_losses = gate(previous_terms, combined, before, incumbent)
        need(not previous_losses, "previous and base indexes conflict on new cases, review changes")
        rejected.append(
            {"withdrawn": sorted(approved), "regressions_against_previous": regressions}
        )
        approved, after = previous_terms, incumbent
    for key, row in rows.items():
        row["search"] = {
            "terms": approved.get(key, {}).get("terms", []),
            "user_cases": 0,
            "probes": 0,
            "before_top1": 0,
            "after_top1": 0,
            "misses": [],
        }
        if row.get("warnings"):
            approved.setdefault(key, {"binding": row["binding"], "terms": []})["warnings"] = row[
                "warnings"
            ]
    for i, (c, a, b) in enumerate(zip(combined, before, after, strict=True)):
        for k in c["expected"]:
            stats = rows[k]["search"]
            stats["user_cases" if i < count else "probes"] += 1
            stats["before_top1"] += int(a["rank"] == 1)
            stats["after_top1"] += int(b["rank"] == 1)
            if b["rank"] != 1:
                stats["misses"].append(i)
    need(all(r["search"]["probes"] for r in rows.values()), "probe coverage missing")
    return (
        {"format": refinement.INDEX, "changes": approved},
        {
            "cases": digest(cases),
            "probes": digest(probes),
            "rejected": rejected,
            "incumbent": statistics_for(cases, incumbent[:count]),
            "before": statistics_for(cases, before[:count]),
            "after": statistics_for(cases, after[:count]),
            "controls_before": statistics_for(probes, before[count:]),
            "controls_after": statistics_for(probes, after[count:]),
            "results": [{"before": a, "after": b} for a, b in zip(before[:count], after[:count])],
        },
    )


def comparisons(folders, pairs, rows):
    """Only native and independently verified fixture runs inform a speed preference."""
    from .work import signature

    if not folders:
        return {}, []
    host = competition.local_host()
    mapping, families, feedback = {}, {}, []
    for item, docs in pairs.get(host["platform"], []):
        card = item["card"]
        for doc in docs:
            action = doc["action"]
            for route in action["routes"]:
                sig = signature(host["platform"], card["app"]["id"], action, route)
                mapping.setdefault(sig, []).append(card["id"] + "/" + action["id"])
    for folder in folders:
        data = survey.read(folder / "comparison.json")
        need(
            data["format"] == "kb-comparison/1" and data["host"] == host,
            "comparison must match the current host",
        )
        for cap in data["decisions"]:
            need(cap in competition.SCENARIOS, "unknown scenario")
            observed = [r for r in data["trials"] if r["capability"] == cap]
            trials = {r["id"]: r for r in observed}
            candidates = {
                c["id"]: c
                for c in competition.candidates(cap, host, "macos.trial.finder.file.size" in trials)
            }
            need(
                candidates.keys() == trials.keys() and len(trials) == len(observed),
                "incomplete comparison roster",
            )
            family = families.setdefault(cap, {"runs": [], "targets": {}, "incomplete": False})
            block = {}
            for key, card in candidates.items():
                action = card["actions"][0]
                sig = signature(host["platform"], card["app"]["id"], action, action["routes"][0])
                targets = family["targets"][key] = mapping.get(sig, [])
                trial = trials[key]
                plan = competition.fixture(cap, card["app"]["name"])
                subject = competition.result_contract(card, plan)
                family.setdefault("contracts", {})[key] = subject
                target, _, _, pin = competition.trial_context(host, card, plan)
                need(
                    trial["pin"] == pin
                    and survey.read(folder / (key + ".card.json")) == card
                    and survey.read(folder / (key + ".plan.json")) == plan,
                    "trial changed, remeasure the affected comparison",
                )
                if trial["source"] == "not_run":
                    continue
                proof = survey.read(folder / (key + ".receipt.json"))
                need(
                    digest(proof) == trial["receipt"] and proof["cases"] == trial["cases"],
                    "changed receipt",
                )
                passed = competition.qualified(proof, card, plan, target)
                need(bool(passed) == trial["qualified"], "qualification mismatch")
                if not passed:
                    failure = "uncertain" if "uncertain" in proof["cases"].values() else "mismatch"
                    for k in targets:
                        feedback.append(
                            refinement.event(
                                rows[k]["binding"],
                                digest([k, digest(proof)]),
                                failure,
                                digest(host),
                            )
                        )
                    continue
                clock = competition.timings(proof)
                need(clock == trial["checked"], "changed trial metrics")
                block[key] = {"receipt": digest(proof), "source": trial["source"], **clock}
            if data["uncertain"] or len(block) != len(candidates):
                family["incomplete"] = True
            if block:
                family["runs"].append(block)
    return families, feedback


def decide(groups, rows):
    for cap, group in groups.items():
        seen, winners, margins = set(), [], []
        group["preferred"] = None
        for block in group["runs"]:
            ranked = sorted(block, key=lambda k: (block[k]["p95_ms"], block[k]["p50_ms"], k))
            receipts = {v["receipt"] for v in block.values()}
            if len(block) < 2 or seen & receipts or block.keys() != group["targets"].keys():
                continue
            seen.update(receipts)
            best, other = (block[k] for k in ranked[:2])
            winners.append(ranked[0])
            margins.append(1 - best["p95_ms"] / other["p95_ms"])
        affected = {k for targets in group["targets"].values() for k in targets}
        group.update(
            independent_batches=len(winners),
            scope="isolated_scenario_only",
            review="repeat_comparison",
        )
        if len(set(group.get("contracts", {}).values())) > 1:
            group["review"] = "different_effects_or_results"
        elif group["incomplete"] or any(rows[k].get("warnings") for k in affected):
            group["review"] = "resolve_failures_first"
        elif len(winners) >= 2 and len(set(winners)) == 1 and min(margins) >= 0.10:
            group.update(preferred=winners[0], review="candidate_only")
        for k in affected:
            rows[k].setdefault("comparisons", []).append(
                {"scenario": cap, "review": group["review"], "preferred_trial": group["preferred"]}
            )


def previous(folder):
    if not folder:
        return {}
    state = survey.read(folder / "cycle.json")
    need(state["format"] == VERSION, "invalid previous cycle")
    report = survey.read(folder / "report.json")
    need(state["report"] == digest(report), "damaged prior observations")
    need(state["delta"] == digest(survey.read(folder / "evolution.json")), "damaged prior index")
    return report


def improve(args):
    try:
        from kirabridge.appcards import advice
    except ImportError as exc:
        raise schema.CardError("robot improve requires the KiraBridge discovery API") from exc
    need(advice.implementation() is refinement, "Atlas contract API unavailable")
    prior = previous(args.previous)
    rows, pairs, offered, probes = corpus(args.dist, args.sites)
    cases = []
    for path in args.cases:
        cases.extend(survey.read(path))
    # A previous gain must be tested again. Never silently drop its regression set.
    ids = {digest(case) for case in cases}
    need(ids.issuperset(prior.get("case_ids", [])), "include the previous labeled cases")
    groups, batch = comparisons(args.comparison, pairs, rows)
    from .flow_feedback import observations

    for path in getattr(args, "flows", []):
        batch.extend(observations(survey.read(path), prior))
    for path in args.events:
        batch.extend(survey.read(path))
    for path in getattr(args, "alerts", []):
        batch.extend(refinement.alerts(rows, prior, survey.read(path)))
    from . import navigation, surface_drafts

    previous_nav = prior.get("navigation", {})
    pages = [survey.read(p) for p in getattr(args, "experience", [])]
    nav = navigation.collect(rows, previous_nav, pages, batch, prior.get("events", []))
    checks, path_checks = [], []
    for path in getattr(args, "readbacks", []):
        checks.extend(refinement.readbacks(rows, survey.read(path)))
    batch.extend(checks)
    for path in getattr(args, "path_checks", []):
        data = survey.read(path)
        need(isinstance(data, list), "expected independent path check list")
        path_checks.extend(data)
    events, stale = refinement.accumulate(rows, prior.get("events", []), batch)
    navigation.finish(rows, nav, previous_nav, checks, path_checks)
    samples = [survey.read(p) for p in getattr(args, "surface_sample", [])]
    surface_drafts.stage(nav, samples, args.sites, pairs)
    decide(groups, rows)
    delta, search = reindex(rows, pairs, offered, probes, cases, prior)
    navigation.project(delta, rows, nav)
    old = prior.get("rows", {})
    changes = {
        k: "added"
        if k not in old
        else "binding"
        if old[k]["binding"] != r["binding"]
        else "experience_or_search"
        for k, r in rows.items()
        if old.get(k) != r
    }
    report = {
        "rows": rows,
        "navigation": nav,
        "recheck": {
            k: {
                "binding": row["binding"],
                "open_by_environment": {
                    env: data["open"]
                    for env, data in row.get("experience", {}).items()
                    if data["open"]
                },
                "routes_by_attempt": {
                    attempt: route
                    for data in row.get("experience", {}).values()
                    for attempt, route in data.get("open_routes", {}).items()
                },
                "checks": row["contract"]["verification"]["after"],
                "search_misses": row["search"]["misses"],
            }
            for k, row in rows.items()
            if row.get("warnings") or row["search"]["misses"]
        },
        "removed": sorted(old.keys() - rows.keys()),
        "changed": changes,
        "case_ids": sorted(ids),
        "events": events,
        "search": search,
        "comparisons": groups,
        "parent": digest(prior) if prior else None,
    }
    summary = {
        "format": VERSION,
        "report": digest(report),
        "delta": digest(delta),
        "actions": dict(Counter(r["platform"] for r in rows.values())),
        "changed": len(changes),
        "removed": len(report["removed"]),
        "with_warnings": sum(bool(r.get("warnings")) for r in rows.values()),
        "with_gaps": sum(bool(r["contract"]["gaps"]) for r in rows.values()),
        "events": len(events),
        "historical": stale,
        "attempts": len(nav["attempts"]),
        "historical_attempts": len(nav["historical"]),
        "segments": len(nav["segments"]),
        "surface_drafts": len(nav["drafts"]),
        "drafts_with_geometry": sum("surface" in d for d in nav["drafts"].values()),
        "search_changes": sum(bool(x["terms"]) for x in delta["changes"].values()),
        "before": search["before"],
        "after": search["after"],
        "controls_before": search["controls_before"],
        "controls_after": search["controls_after"],
        "preferences": {k: g["preferred"] for k, g in groups.items()},
        "new_receipts": 0,
        "installed": False,
    }
    args.out.mkdir(exist_ok=False, parents=True)
    if nav["drafts"]:
        drafts = args.out / "surface-drafts"
        drafts.mkdir()
        for attempt, draft in nav["drafts"].items():
            competition.write(drafts, attempt + ".json", draft)
    competition.write(args.out, "report.json", report)
    competition.write(args.out, "evolution.json", delta)
    competition.write(args.out, "cycle.json", summary)  # completion marker written last
    return summary, True
