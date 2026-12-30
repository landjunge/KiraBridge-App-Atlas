"""Trial engine: one bound execution per attempt, judged by an independent oracle.

The oracle reads the file system itself and ignores whatever the route reports.
An unclear outcome stops the whole series: no retry and no other route.
"""

import base64
import math
import platform
import statistics
import sys
import tempfile
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from . import execpath, schema, status
from .oracles import ORACLES
from .runners import Blocked, Refused, Uncertain, run


def nfc(name):
    return unicodedata.normalize("NFC", name)


def inside(root, relative):
    given = root / relative
    if any(p.is_symlink() for p in (given, *given.parents) if p.is_relative_to(root)):
        raise schema.CardError("symlink in fixture path")
    path = given.resolve()
    if not path.is_relative_to(root) or path == root:
        raise schema.CardError(f"path leaves the test folder: {relative}")
    return path


def snapshot(root):
    # HFS+ returns names decomposed; compare them in one form.
    return {nfc(p.relative_to(root).as_posix()):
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
    try:
        path = inside(root, expect["file"])
    except schema.CardError:
        return False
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
        started = time.perf_counter()
        try:
            # Like a real call: the program starts in an empty folder, not next to the files.
            with tempfile.TemporaryDirectory(prefix="atlas-run-") as empty:
                result = runner(card, route, values, Path(empty))
        except Refused:
            # The runner's own rule refused: right for a case that must be refused.
            return ("pass" if refused and snapshot(root) == before else "blocked"), {}, True
        except Blocked:
            return "blocked", {}, True
        except Uncertain:
            return "uncertain", {}, True
        after = snapshot(root)
        allowed = {nfc(e["file"]) for e in case["expect"]}
        untouched = all(after.get(n) == d for n, d in before.items() if n not in allowed)
        no_extras = set(after) - set(before) <= allowed
        ok = (all(check(e, root) for e in case["expect"]) and untouched and no_extras
              and (not refused or before == after)
              and (refused or result["accepted"]))
        ack_ok = result["accepted"] is not refused
        measured = {**result["metrics"], "checked_ms": (time.perf_counter() - started) * 1000}
        return ("pass" if ok else "fail"), measured, ack_ok


# File names real users have. Five equal runs never find what these find.
NAMES = ("", " mit Leerzeichen", " Ümlaut é ß", " (Kopie) 'x' & y", " " + "lang" * 20)


def renamed(action, case, number):
    """The same case under other file names: only paths passed as parameters are renamed."""
    suffix = NAMES[number % len(NAMES)]
    if not suffix or case.get("names") == "fixed":
        return case
    paths = {case["values"][n] for n, s in action["params"].items()
             if s["type"] in ("input_file", "output_file")}
    names = {}
    for path in paths:
        base = path.rpartition("/")[2]
        stem, dot, ext = base.partition(".")
        names[base] = stem, f"{stem}{suffix}{dot}{ext}"

    def part(text):
        """One path component: the name itself, or one derived from it ("name.txt.gz")."""
        for base, (stem, new) in names.items():
            if text == base:
                return new
        for base, (stem, _) in names.items():
            if stem and (text == stem or text.startswith(stem + ".")):
                return stem + suffix + text[len(stem):]
        # "append": the program writes <name><counter>, as split does.
        for stem, _ in names.values():
            if case.get("derived") == "append" and stem and text.startswith(stem):
                return stem + suffix + text[len(stem):]
        return text

    def move(path):
        return "/".join(part(p) for p in path.split("/"))

    def refer(value):
        """What an expectation says about a renamed file: its path, name or archive member."""
        if isinstance(value, str):
            return move(value) if value in paths or value in names else value
        if isinstance(value, dict):
            return {move(k): refer(v) for k, v in value.items()}
        return [refer(v) for v in value] if isinstance(value, list) else value

    return {**case, "files": {move(k): v for k, v in case["files"].items()},
            "expect": [{k: move(v) if k == "file" else refer(v) for k, v in e.items()}
                       for e in case["expect"]],
            "values": {k: move(v) if v in paths else v
                       for k, v in case["values"].items()}}


def timing_metrics(samples, precision=1):
    """First measured attempt, then repeat percentiles. Only call with ordered raw samples."""
    schema.need(samples and all(type(v) in (float, int) and 0 <= v < math.inf for v in samples),
                "expected non-negative finite durations in call order")
    repeated = sorted(samples[1:] or samples)
    return {"p50_ms": round(statistics.median(repeated), precision),
            "p95_ms": round(repeated[math.ceil(0.95 * len(repeated)) - 1], precision),
            "cold_ms": round(samples[0], precision)}


def series(once, negative, runs):
    """once(number) and negative() return (outcome, metrics, ack_ok). Stops at the first
    attempt that does not pass."""
    cases, timings, cpu, rss, passed, done, ack = {}, [], [], [], 0, 0, True
    samples = []
    while done < runs:
        outcome, metrics, accepted = once(done)
        ack = ack and accepted
        samples.append({"outcome": outcome, **{k: round(metrics[k], 4)
                                              for k in ("ms", "checked_ms") if k in metrics}})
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
        cases["negative"], _, refused = negative()
        ack = ack and refused
        # Each positive attempt also proved that the control objects stayed unchanged.
        cases["control_unchanged"] = "pass"
    metrics = {}
    if timings:
        metrics = timing_metrics(timings)
        for key, values in (("cpu_ms", cpu), ("max_rss_kb", rss)):
            if all(v is not None for v in values):
                metrics[key] = max(values)
    # ack False: callers must check the result themselves; the route reports success anyway.
    return {"runs": done, "passed": passed, "cases": cases, "metrics": metrics,
            "ack_reliable": ack, "samples": samples}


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


def windows_copy(card, route, values, cwd):
    from .winapps import files

    from .runners import check_values

    action = next(a for a in card["actions"] if route in a["routes"])
    if (sys.platform != "win32" or card["app"]["id"] != "Microsoft.Windows.Explorer"
            or route["adapter"] != "windows.explorer" or route["operation"] != "copy"
            or route["params"] != {"source": "{source}", "target": "{target}"}
            or action["params"] != {"source": {"type": "input_file", "kind": "file"},
                                    "target": {"type": "output_file", "kind": "file"}}
            or action.get("on_existing") != "fail"):
        raise Blocked("requires Windows Explorer copy with two bound files")
    check_values(card, route, values)
    return files.run(route, values)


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
    native = runner is run
    if native and card["platform"] == "windows" and route.get("adapter") == "windows.explorer":
        runner = windows_copy
    result = series(lambda n: attempt(card, action, route, cases[n], runner),
                    lambda: attempt(card, action, route, plan["negative"], runner), runs)
    if card["format"] == schema.FORMAT_2:
        result["variants"] = len({schema.digest(c) for c in cases[:result["passed"]]})
        result["path"] = execpath.fingerprint(
            route["kind"], *status.apple_app(card, route))
    if runner is windows_copy and native:
        from .winapps import files
        result["adapter"] = {"id": route["adapter"], "sha256": files.fingerprint(route["adapter"])}
    return receipt(card, action, route, host, result,
                   "native" if native else "simulated", plan, "filesystem")
