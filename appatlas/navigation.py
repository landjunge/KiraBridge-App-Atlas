"""Private, incremental observations for robot improve. No executor, receipts or page data."""

from collections import defaultdict
from statistics import median

from . import refinement as ref
from .schema import digest, need

_IDS = {"binding", "attempt", "environment", "task", "subject"}
_FIELDS = _IDS | {"format", "state", "category", "elapsed_ms", "platform"}
_STATES = ["checked", "returned", "partial", "blocked", "unclear", "aborted", "failed", "pending"]
_CATEGORIES = [
    "none",
    "unavailable",
    "uncertain",
    "mismatch",
    "wrong_target",
    "mask_miss",
    "ambiguous",
    "interrupted",
    "failed",
    "unbound",
]


def opaque(value):
    return isinstance(value, str) and ref.SHA.fullmatch(value) is not None


def duration(value):
    return type(value) is int and 0 <= value <= 86_400_000


def sequence(ids):
    return (
        isinstance(ids, list)
        and len(ids) <= 16
        and all(map(opaque, ids))
        and len(set(ids)) == len(ids)
    )


def validate(row):
    need(
        isinstance(row, dict)
        and row.keys() - {"note"} == _FIELDS
        and row["format"] == "kb-card-attempt/1"
        and all(opaque(row[k]) for k in _IDS)
        and duration(row["elapsed_ms"])
        and row["platform"] in ("macos", "windows", "linux", "web", "unknown")
        and row["state"] in _STATES
        and row["category"] in _CATEGORIES,
        "invalid attempt",
    )
    if "note" not in row:
        return
    note = row["note"]
    need(
        isinstance(note, dict)
        and note.keys() == {"issue", "steps", "alternative", "completed", "elapsed_ms"}
        and note["issue"] in (*ref.FLAG, "ok", "partial")
        and (note["completed"] is None or type(note["completed"]) is bool)
        and (note["elapsed_ms"] is None or duration(note["elapsed_ms"])),
        "invalid note",
    )
    steps, alt, attempt = note["steps"], note["alternative"], row["attempt"]
    need(
        sequence(steps)
        and (not steps or attempt in steps)
        and (
            alt is None
            or (
                opaque(alt)
                and alt != attempt
                and (not steps or alt in steps[steps.index(attempt) + 1 :])
            )
        ),
        "invalid step references",
    )


def merge(prior, pages):
    """Delta pages may update the note once. A replay of the unannotated page never removes it."""
    records = {}
    for page in [prior.get("attempts", []), *pages]:
        if isinstance(page, dict):
            need(
                page.keys() == {"records", "next", "more"}
                and type(page["more"]) is bool
                and type(page["next"]) is int
                and page["next"] >= 0,
                "invalid export page",
            )
            page = page["records"]
        need(isinstance(page, list), "expected an experience page or record list")
        for record in page:
            validate(record)
            key = record["attempt"]
            if key in records:
                old = records[key]
                need(
                    all(old[k] == record[k] for k in _FIELDS)
                    and (
                        "note" not in old or "note" not in record or old["note"] == record["note"]
                    ),
                    "conflicting attempt",
                )
                if "note" in old:
                    continue
            records[key] = record
    for row in records.values():
        note = row.get("note", {})
        for key in [*note.get("steps", []), note.get("alternative")]:
            if key in records:
                need(records[key]["environment"] == row["environment"], "different environments")
    return records


def subjects(row):
    source = row["source"]
    if row["platform"] == "web":
        return {digest([row["binding"], step]): step for step in row["contract"]["steps"]}
    return {digest([source["package"], sha]): route for route, sha in source["routes"].items()}


def signals(record):
    issue = record.get("note", {}).get("issue")
    issues = set()
    if issue in ref.FLAG:
        issues.add(issue)
    if issue == "partial":
        issues.add("uncertain")
    category = record["category"]
    if category in ref.FLAG:
        issues.add(category)
    elif record["state"] not in ("returned", "checked"):
        issues.add("unavailable" if record["state"] == "blocked" else "uncertain")
    return sorted(issues)


def collect(rows, prior, pages, batch, previous_events=()):
    records = merge(prior, pages)
    by_binding = {r["binding"]: k for k, r in rows.items()}
    active, historical = {}, []
    earlier = {e["attempt"]: e for e in previous_events}
    alerts = {}
    for event in [*previous_events, *batch]:
        if isinstance(event, dict) and "subject" in event and opaque(event.get("attempt")):
            identity = event["attempt"]
            need(alerts.setdefault(identity, event) == event, "conflicting alerts")
    redundant = set()
    legacy = dict(prior.get("alert_digests", {}))
    for attempt, record in records.items():
        key = by_binding.get(record["binding"])
        if key is None or record["category"] == "unbound":
            historical.append(attempt)
            continue
        row = rows[key]
        step = subjects(row).get(record["subject"])
        need(row["platform"] == record["platform"] and step, "foreign step or route")
        entry = {"key": key, "step": step, "signals": {}}
        active[attempt] = entry
        for issue in signals(record):
            # Legacy write alert and new automatic signal refer to the SAME dispatch.
            old = alerts.get(attempt)
            identifier = digest(["card-signal/1", attempt, issue])
            if old and issue == record["category"] and issue in ("uncertain", "mismatch"):
                need(
                    old.get("outcome") == "uncertain"
                    and all(old.get(f) == record[f] for f in ("subject", "binding", "environment"))
                    and old
                    == ref.event(
                        record["binding"],
                        attempt,
                        "uncertain",
                        record["environment"],
                        readback=old.get("readback"),
                        subject=record["subject"],
                    ),
                    "alert disagrees with execution",
                )
                need(legacy.setdefault(attempt, digest(old)) == digest(old), "conflicting alert")
                if identifier not in earlier:
                    entry["signals"][issue] = attempt
                    continue
                redundant.add(attempt)
            entry["signals"][issue] = identifier
            batch.append(ref.event(record["binding"], identifier, issue, record["environment"]))
    if redundant:
        batch[:] = [
            e
            for e in batch
            if not (
                isinstance(e, dict)
                and "subject" in e
                and opaque(e.get("attempt"))
                and e["attempt"] in redundant
            )
        ]
    return {
        "attempts": list(records.values()),
        "historical": historical,
        "active": active,
        "alert_digests": legacy,
    }


def _proofs(prior, checks, records, active):
    # Only the independent readback input can establish this link. An ordinary event, an
    # adapter's checked status, and a positive human/assistant note do not qualify.
    proofs = {c["attempt"]: c for c in prior.get("verified_checks", [])}
    for check in checks:
        attempt = check["attempt"]
        if attempt not in records:
            continue
        need(
            attempt in active
            and all(records[attempt][k] == check[k] for k in ("environment", "binding")),
            "readback does not match attempt",
        )
        if check["outcome"] == "observed":
            proofs[attempt] = check
    return list(proofs.values())


def _path(row, records):
    need(
        isinstance(row, dict)
        and row.keys() == {"steps", "scenario", "states", "elapsed_ms", "independent"}
        and row["independent"] is True
        and opaque(row["scenario"])
        and duration(row["elapsed_ms"])
        and row["elapsed_ms"] > 0
        and sequence(row["steps"])
        and row["steps"]
        and isinstance(row["states"], list)
        and len(row["states"]) == len(row["steps"]) + 1
        and all(map(opaque, row["states"])),
        "invalid independent path check",
    )
    steps = row["steps"]
    need(
        all(k in records for k in steps)
        and len({records[k]["environment"] for k in steps}) == 1
        and len({records[k]["task"] for k in steps}) == len(steps)
        and row["elapsed_ms"] >= sum(records[k]["elapsed_ms"] for k in steps),
        "unrelated steps or incomplete total duration",
    )

    # Require the actual consecutive order. Never bridge a gap by deleting a failed step.
    def matches(k):
        proposal = records[k].get("note", {}).get("steps", [])
        if steps[0] not in proposal:
            return False
        start = proposal.index(steps[0])
        return proposal[start : start + len(steps)] == steps

    need(
        any(matches(k) for k in steps)
        or len(steps) == 1
        or any(matches(k) for k in records if k not in steps),
        "path not recorded",
    )


def _paths(rows, records, nav, prior, path_checks):
    active = nav["active"]
    paths, trials, used = {}, defaultdict(lambda: defaultdict(list)), set()
    for path in [*prior.get("path_checks", []), *path_checks]:
        _path(path, records)
        steps = path["steps"]
        identity = digest(steps)
        need(identity not in paths or paths[identity] == path, "conflicting path check")
        paths[identity] = path
    segments, boundaries = {}, {}
    for identifier, path in paths.items():
        steps, states = path["steps"], path["states"]
        for i, attempt in enumerate(steps):
            transition = states[i : i + 2]
            need(
                boundaries.setdefault(attempt, transition) == transition,
                "contradictory boundaries for one dispatch",
            )
        environment = records[steps[0]]["environment"]
        trace = []
        for n, s in enumerate(steps):
            if active.get(s, {}).get("status") != "confirmed":
                continue
            r, target = records[s], active[s]
            edge = [r["binding"], r["subject"], states[n], states[n + 1]]
            trace.append(edge)
            segment = segments.setdefault(
                digest([environment, edge]),
                {
                    "environment": environment,
                    "key": target["key"],
                    "step": target["step"],
                    "binding": r["binding"],
                    "from": states[n],
                    "to": states[n + 1],
                    "attempts": [],
                },
            )
            if s not in segment["attempts"]:
                segment["attempts"].append(s)
        if len(trace) != len(steps):
            continue
        goals = [
            note.get("completed")
            for s in steps
            if (note := records[s].get("note", {})).get("steps") == steps
        ]
        if True not in goals or False in goals:
            continue
        # Compare only equal scenarios, start/end states and equivalent effect boundaries.
        contracts = [rows[active[s]["key"]]["contract"] for s in steps]
        if any(c["gaps"] for c in contracts):
            continue
        # Preserve the order and multiplicity of writes. Extra side-effect-free reads may
        # make two equivalent routes differ in step count.
        effects = [
            digest([c["effect"], c["side_effects"], c["safety"]])
            for c in contracts
            if c["effect"] not in ("read", "lesen") or c["side_effects"]
        ]
        scope = digest(
            [
                environment,
                path["scenario"],
                states[0],
                states[-1],
                effects,
                contracts[-1]["safety"],
                contracts[-1]["result"],
                contracts[-1]["verification"]["after"],
            ]
        )
        trial = digest(trace)
        tasks = {(scope, records[s]["task"]) for s in steps}
        if tasks & used:
            continue
        used.update(tasks)
        trials[scope][trial].append((len(steps), path["elapsed_ms"], identifier))
    comparisons = {}
    for scope, candidates in trials.items():
        repeated = {
            key: {
                "steps": runs[0][0],
                "median_ms": median(t for _, t, _ in runs),
                "checks": sorted(r for _, _, r in runs),
            }
            for key, runs in candidates.items()
            if len(runs) >= 2
        }
        if len(repeated) >= 2:

            def winners(field, repeated=repeated):
                best = min(r[field] for r in repeated.values())
                return sorted(k for k, r in repeated.items() if r[field] == best)

            comparisons[scope] = {
                "candidates": repeated,
                "fewest": winners("steps"),
                "fastest": winners("median_ms"),
                "automatic": False,
            }
    nav.update(path_checks=list(paths.values()), segments=segments, comparisons=comparisons)


def _draft(row, target, rec, reached):
    contract = row["contract"]
    return {
        "format": "kb-surface-draft/1",
        "binding": row["binding"],
        "platform": row["platform"],
        "environment": rec["environment"],
        "target": target["key"],
        "step": target["step"],
        "subject": rec["subject"],
        "last_confirmed": reached,
        "goal": contract["result"],
        "before": contract["verification"]["before"],
        "after": contract["verification"]["after"],
        "known_surfaces": [s["sha256"] for s in contract.get("surfaces", []) if "sha256" in s],
        "requires": [
            "check_direct_routes",
            "identify_live_state",
            "capture_unique_anchor",
            "verify_hit_target",
            "independent_result_check",
        ],
        "status": "draft",
        "executable": False,
    }


def finish(rows, nav, prior, checks, path_checks):
    records = {r["attempt"]: r for r in nav["attempts"]}
    active = nav["active"]
    nav["verified_checks"] = _proofs(prior, checks, records, active)
    proved = {c["attempt"] for c in nav["verified_checks"]}
    held, unknown = set(), set()
    tracked = {signal for target in active.values() for signal in target["signals"].values()}
    for attempt, target in active.items():
        r = records[attempt]
        health = rows[target["key"]].get("experience", {}).get(r["environment"], {})
        opened = set(health.get("open", []))
        if opened - tracked:
            unknown.add((r["environment"], r["binding"]))
        target["open"] = sorted(i for i, s in target["signals"].items() if s in opened)
        if target["open"]:
            held.add((r["environment"], r["binding"], r["subject"]))
    for attempt, target in active.items():
        r = records[attempt]
        if target["open"]:
            status = "open"
        elif attempt in proved and not target["signals"] and r["state"] in ("checked", "returned"):
            blocked = (r["environment"], r["binding"], r["subject"]) in held or (
                r["environment"],
                r["binding"],
            ) in unknown
            status = "recheck" if blocked else "confirmed"
        else:
            status = "investigated" if target["signals"] else "reported"
        target["status"] = status
    _paths(rows, records, nav, prior, path_checks)
    drafts = nav["drafts"] = {}
    for attempt, target in active.items():
        if "mask_miss" not in target["open"]:
            continue
        r = records[attempt]
        row = rows[target["key"]]
        steps = r.get("note", {}).get("steps", [])
        reached = []
        for s in steps:
            if s == attempt or active.get(s, {}).get("status") != "confirmed":
                break
            reached.append(s)
        # Only a checked route of this very action can obviate a desktop template.
        routes = [
            s
            for s, t in active.items()
            if t["key"] == target["key"]
            and t["status"] == "confirmed"
            and t["step"] != target["step"]
            and records[s]["environment"] == r["environment"]
        ]
        if routes and row["platform"] != "web":
            target["direct_candidates"] = routes
            continue
        drafts[attempt] = _draft(row, target, r, reached)
        old = prior.get("drafts", {}).get(attempt, {})
        if "surface" in old and old.get("binding") == r["binding"]:
            drafts[attempt]["surface"] = old["surface"]
    return nav


def project(delta, rows, nav):
    """Only public step identifiers go into discovery. No attempt IDs or device information."""
    for kind, targets in (
        ("segment_review", nav["segments"].values()),
        ("open_steps", (v for v in nav["active"].values() if v["open"])),
    ):
        for target in targets:
            row = rows[target["key"]]
            entry = delta["changes"].setdefault(
                row["key"], {"binding": row["binding"], "warnings": [], "terms": []}
            )
            group = entry.setdefault(kind, [])
            if target["step"] not in group:
                group.append(target["step"])
                group.sort()
