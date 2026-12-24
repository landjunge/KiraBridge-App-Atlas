"""Trial engine: one bound execution per attempt, judged by an independent oracle.

The oracle reads the file system itself and ignores whatever the route reports.
An unclear outcome stops the whole series: no retry and no other route.
"""

import base64
import math
import platform
import statistics
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from . import execpath, schema
from .oracles import ORACLES
from .runners import Blocked, Uncertain, run


def inside(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or path == root:
        raise schema.CardError(f"path leaves the test folder: {relative}")
    return path


def snapshot(root):
    return {p.relative_to(root).as_posix():
            "link" if p.is_symlink() else schema.digest(p.read_bytes())
            for p in sorted(root.rglob("*")) if p.is_file() or p.is_symlink()}


def bind(action, values, root):
    if set(values) != set(action["params"]):
        raise schema.CardError("parameters do not match the action")
    bound = {}
    for name, spec in action["params"].items():
        value = values[name]
        if spec["type"] in ("input_file", "output_file"):
            value = str(inside(root, value))
        elif spec["type"] == "integer":
            if type(value) is not int:
                raise schema.CardError(f"{name}: integer expected")
            if not spec.get("min", value) <= value <= spec.get("max", value):
                raise schema.CardError(f"{name}: outside the allowed range")
        elif spec["type"] == "choice":
            if value not in spec["choices"]:
                raise schema.CardError(f"{name}: not an allowed choice")
        elif not isinstance(value, str) or value.startswith("-"):
            raise schema.CardError(f"{name}: text must not look like an option")
        bound[name] = str(value)
    return bound


def check(expect, root):
    path = inside(root, expect["file"])
    kind = expect["is"]
    if kind == "absent":
        return not path.exists()
    if not path.is_file() or path.is_symlink():
        return False
    if kind not in ORACLES:
        raise schema.CardError(f"unknown expectation {kind!r}")
    return ORACLES[kind](path, expect, root)


def attempt(card, action, route, case, runner):
    """Returns (outcome, metrics, ack_ok). outcome: pass, fail, blocked or uncertain.

    A refused case is judged by the unchanged state alone; ack_ok records whether the route
    also reported the refusal, which some tools do not.
    """
    with tempfile.TemporaryDirectory(prefix="atlas-trial-") as tmp:
        root = Path(tmp).resolve()
        for name, content in case["files"].items():
            path = inside(root, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            # Text, or {"base64": "..."} for binary fixtures.
            data = (base64.b64decode(content["base64"], validate=True)
                    if isinstance(content, dict) else content.encode("utf-8"))
            path.write_bytes(data)
        before = snapshot(root)
        values = bind(action, case["values"], root)
        refused = case.get("refused", False)
        if not case.get("expect"):
            raise schema.CardError("a case needs at least one expected state")
        # The expected state must not already hold, otherwise success proves nothing.
        if not refused and all(check(e, root) for e in case["expect"]):
            raise schema.CardError("oracle is already satisfied before execution")
        try:
            result = runner(card, route, values, root)
        except Blocked:
            return "blocked", {}, True
        except Uncertain:
            return "uncertain", {}, True
        after = snapshot(root)
        allowed = {e["file"] for e in case["expect"]}
        untouched = all(after.get(n) == d for n, d in before.items() if n not in allowed)
        no_extras = set(after) - set(before) <= allowed
        ok = (all(check(e, root) for e in case["expect"]) and untouched and no_extras
              and (refused or result["accepted"]))
        ack_ok = result["accepted"] is not refused
        return ("pass" if ok else "fail"), result["metrics"], ack_ok


# File names real users have. Five equal runs never find what these find.
NAMES = ("", " mit Leerzeichen", " Ümlaut é ß", " (Kopie) 'x' & y", " " + "lang" * 20)


def renamed(action, case, number):
    """The same case under other file names: only paths passed as parameters are renamed."""
    suffix = NAMES[number % len(NAMES)]
    if not suffix or case.get("names") == "fixed":
        return case
    paths = {case["values"][n] for n, s in action["params"].items()
             if s["type"] in ("input_file", "output_file")}
    table = {}
    for path in paths:
        head, slash, tail = path.rpartition("/")
        stem, dot, ext = tail.partition(".")
        table[path] = f"{head}{slash}{stem}{suffix}{dot}{ext}"

    def move(path):
        for old in sorted(table, key=len, reverse=True):
            if path == old or path.startswith(old + "/"):
                return table[old] + path[len(old):]
        return path

    return {**case, "files": {move(k): v for k, v in case["files"].items()},
            "expect": [{**e, "file": move(e["file"])} for e in case["expect"]],
            "values": {k: table.get(v, v) if isinstance(v, str) else v
                       for k, v in case["values"].items()}}


def series(once, negative, runs):
    """once(number) and negative() return (outcome, metrics, ack_ok). Stops at the first
    attempt that does not pass."""
    cases, timings, cpu, rss, passed, done, ack = {}, [], [], [], 0, 0, True
    while done < runs:
        outcome, metrics, _ = once(done)
        done += 1
        if metrics:
            timings.append(metrics["ms"])
            cpu.append(metrics.get("cpu_ms"))
            rss.append(metrics.get("max_rss_kb"))
        passed += outcome == "pass"
        cases["positive"] = outcome
        if outcome != "pass":
            break
    if cases["positive"] == "pass":
        cases["negative"], _, ack = negative()
        # Each positive attempt also proved that the control objects stayed unchanged.
        cases["control_unchanged"] = "pass"
    metrics = {}
    if timings:
        # The first call pays for starting up; report it apart from the repeated ones.
        cold = round(timings[0], 1)
        ordered = sorted(timings[1:] or timings)
        metrics = {"p50_ms": round(statistics.median(ordered), 1),
                   "p95_ms": round(ordered[math.ceil(0.95 * len(ordered)) - 1], 1),
                   "cold_ms": cold}
        for key, values in (("cpu_ms", cpu), ("max_rss_kb", rss)):
            if all(v is not None for v in values):
                metrics[key] = max(values)
    # ack False: callers must check the result themselves; the route reports success anyway.
    return {"runs": done, "passed": passed, "cases": cases, "metrics": metrics,
            "ack_reliable": ack}


def receipt(card, action, route, host, result, mode, plan, oracle):
    return {
        "format": "kb-receipt/1",
        "mode": mode,
        "action": action["id"],
        "route": route["id"],
        "digest": schema.action_digest(card, action, route),
        "plan_sha256": schema.digest(plan),
        "oracle": oracle,
        "host": {k: host[k] for k in ("platform", "os", "arch", "locale", "version", "build")},
        "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        **result,
    }


def verify(card, action_id, route_id, plan, host, runs=5, runner=run):
    """plan: {"positive": case, "negative": case}. A replaced runner is always a simulation."""
    schema.validate(card)
    action = next(a for a in card["actions"] if a["id"] == action_id)
    route = next(r for r in action["routes"] if r["id"] == route_id)
    if card["platform"] != host["platform"]:
        raise schema.CardError("card platform differs from this host")
    if runs < 1 or not plan["negative"].get("refused"):
        raise schema.CardError("need at least one run and a negative case marked refused")
    positive = plan["positive"] if isinstance(plan["positive"], list) else [plan["positive"]]
    cases = [positive[n % len(positive)] for n in range(runs)]
    if card["format"] == schema.FORMAT_2:
        cases = [renamed(action, case, n) for n, case in enumerate(cases)]
    result = series(lambda n: attempt(card, action, route, cases[n], runner),
                    lambda: attempt(card, action, route, plan["negative"], runner), runs)
    if card["format"] == schema.FORMAT_2:
        result["variants"] = len({schema.digest(c) for c in cases[:result["passed"]]})
        result["path"] = execpath.fingerprint(route["kind"])
    return receipt(card, action, route, host, result,
                   "native" if runner is run else "simulated", plan, "filesystem")
