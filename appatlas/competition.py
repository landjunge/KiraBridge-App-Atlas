"""Bounded comparisons over freshly generated private fixtures. No user paths or commands."""

import base64
import io
import json
import math
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from . import discover, execpath, fingerprints, jxa, package, robot, runners, schema, status, verify
from .schema import digest, need

# A capability is a postcondition. Metadata preservation, for example, is not file.copy.
# Only these exact operations have safe, automatic setup, reset, controls and oracles.
# Do not convert an arbitrary card from a scan into executable arguments.
SCENARIOS = {
    "file.copy": ("Datei kopieren", "Copy file", {
        "macos": {"cp": "{source} {target}", "ditto": "{source} {target}"},
        "linux": {"linux-copy": "{source} {target}", "linux-cat": "{source}"},
        "windows": {"windows.explorer": None}}),
    "archive.extract": ("ZIP entpacken", "Extract ZIP", {
        "macos": {"ditto": "-x -k {source} {target}", "unzip": "-q {source} -d {target}"}}),
    "file.size": ("Dateigröße lesen", "Read file size", {
        "macos": {"stat": "-f %z {source}", "wc": "-c {source}"}}),
}
RUNS = 6  # first call, five warm calls


def local_host():
    host = discover.host()
    if sys.platform == "darwin":
        build = subprocess.check_output(["/usr/bin/sw_vers", "-buildVersion"],
                                        text=True, timeout=5).strip()
    elif sys.platform == "win32":
        from os import environ
        try:
            from kirabridge_app_adapters.installs import win_install
        except ImportError as exc:
            raise schema.CardError("Explorer version requires App Adapters") from exc
        version = win_install(Path(environ["SystemRoot"]) / "explorer.exe").version
        need(version, "Windows Explorer version unknown")
        return {**host, "version": version, "build": platform.version()}
    else:
        build = platform.release()
    return {**host, "version": host["os"], "build": build}


def candidates(capability, host, finder=False):
    """Synthesize one standalone /2 candidate per reviewed implementation on this OS."""
    title, english, systems = SCENARIOS[capability]
    system = host["platform"]
    if finder and system == "macos" and capability == "file.size":
        from .providers import Finder
        app = discover.macos_app(Finder.bundle)[0]
        action = robot.action_for("get.file.size",
                                  {"command": "get", "class": "file", "property": "size"},
                                  {"object": {"type": "app_object"}}, "read")
        yield schema.validate({
            "format": schema.FORMAT_2, "id": "macos.trial.finder.file.size", "version": 1,
            "platform": system, "app": {"id": app["id"], "name": "Finder"},
            "compat": {"builds": [{"version": app["version"], "build": app["build"]}],
                       "archs": [host["arch"]], "locales": [host["locale"]]},
            "layers": [], "actions": [action],
            "origin": {"author": "App Atlas robot", "sources": ["Finder dictionary"]}})
    for tool, args in systems.get(system, {}).items():
        if args is None:
            route = {"id": "copy", "kind": "adapter", "adapter": tool, "operation": "copy",
                     "params": {"source": "{source}", "target": "{target}"}}
            app_id = "Microsoft.Windows.Explorer"
        else:
            route = {"id": "cli", "kind": "cli", "tool": tool, "args": args.split()}
            if tool in ("stat", "wc", "linux-cat"):
                route["stdout"] = "{target}"
            app_id = "com.apple." + tool if system == "macos" else tool
        action = {"id": capability, "title": title, "capability": capability, "effect": "write",
                  "intents": {"de": [title], "en": [english]}, "on_existing": "fail",
                  "params": {"source": {"type": "input_file", "kind": "file"},
                             "target": {"type": "output_file", "kind": (
                                 "directory" if capability == "archive.extract" else "file")}},
                  "routes": [route]}
        yield schema.validate({
            "format": schema.FORMAT_2, "id": f"{system}.trial.{tool}.{capability}",
            "version": 1, "platform": system, "app": {"id": app_id, "name": tool},
            "compat": {"builds": [{"version": host["version"], "build": host["build"]}],
                       "archs": [host["arch"]], "locales": [host["locale"]]},
            "layers": [], "actions": [action],
            "origin": {"author": "App Atlas robot", "sources": [
                "isolated comparison", "appatlas.competition", tool]}})


def fixture(capability, tool):
    """Same input, distractor, collision and missing object for every route of a family."""
    data = "Nordlicht 47 – Größe\n".encode() + b"\x00\xff"
    source, target = "A/probe.bin", "A/out"
    expect = [{"file": target, "is": "sha256", "sha256": digest(data)}]
    if capability == "archive.extract":
        source = "A/probe.zip"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as archive:
            archive.writestr(zipfile.ZipInfo("nested/test.bin"), data)
            archive.writestr(zipfile.ZipInfo("other.txt"), b"control")
        expect = [{"file": target + "/nested/test.bin", "is": "sha256", "sha256": digest(data)},
                  {"file": target + "/other.txt", "is": "equals", "text": "control"}]
        data = buf.getvalue()
    if capability == "file.size":
        expect = [{"file": target, "is": "equals", "text": str(len(data)) + "\n"}]
        if tool == "wc":
            expect = [{"file": target, "is": "lines_with_source", "source": source,
                       "template": f"{len(data):8} {{source}}\n"}]
    shared = {"B/" + source.split("/")[1]: "Süd", "A/neighbour": "unchanged"}
    values = {"source": source, "target": target}
    files = {**shared, source: {"base64": base64.b64encode(data).decode()}}
    if tool == "Finder":
        return {"source": source, "files": files, "negative": "A/missing.bin",
                "twin": "B/probe.bin", "oracle": "stat.st_size", "variants": list(verify.NAMES)}
    return {"positive": {"files": files, "values": values, "expect": expect},
            "negative": {"files": shared, "values": values, "refused": True,
                         "expect": [{"file": target, "is": "absent"}]},
            "collision": {"files": {**files, target: "old"}, "values": values, "refused": True,
                          "expect": [{"file": target, "is": "equals", "text": "old"}]}}


def timings(receipt):
    """One clock from invocation through independent readback. Never mix with connector time."""
    values = [s.get("checked_ms") for s in receipt["samples"]]
    if len(values) != RUNS or not all(type(v) in (float, int) and 0 < v < math.inf for v in values):
        return None
    warm = sorted(values[1:])
    return {"cold_ms": values[0], "p50_ms": statistics.median(warm),
            "p95_ms": warm[math.ceil(0.95 * len(warm)) - 1], "max_ms": max(warm),
            "warm_runs": len(warm), "over_5s": sum(v > 5000 for v in warm)}


def qualified(proof, card, plan, host):
    action = card["actions"][0]
    route = action["routes"][0]
    return (proof.get("action") == action["id"] and proof.get("route") == route["id"]
            and proof.get("runs") == RUNS and isinstance(proof.get("samples"), list)
            and len(proof["samples"]) == RUNS and proof.get("utc")
            and proof.get("plan_sha256") == digest(plan) and not proof.get("carried")
            and proof.get("ack_reliable") is True and proof.get("oracle") == "filesystem"
            and proof.get("cases", {}).get(
                "twin" if route["kind"] == "apple_event" else "collision") == "pass"
            and status.passes(proof, card, action, route, host, "native")
            and all(isinstance(s, dict) and s.get("outcome") == "pass" for s in proof["samples"])
            and bool(timings(proof)))


def finder_size(out, card, host, plan):
    """Finder does not resolve every OS temp path. Use only a new folder under our own run."""
    from .providers import Finder

    action = card["actions"][0]
    route = action["routes"][0]
    used = jxa.adapter_info(Finder.bundle)
    used = {**used, "files": used["sha256"], "sha256": fingerprints.execution(Finder.bundle)}

    def observe(n, *, missing=False, twin=False):
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            root = Path(tmp).resolve()
            for name, value in plan["files"].items():
                path = verify.inside(root, name)
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(base64.b64decode(value["base64"]) if isinstance(value, dict)
                                 else value.encode())
            source = root / plan["source"]
            target = source.with_name(source.stem + verify.NAMES[n % len(verify.NAMES)] + ".bin")
            source.rename(target)
            if missing or twin:
                target = root / plan["negative" if missing else "twin"]
            expected = None if missing else target.stat().st_size
            before = verify.snapshot(root)
            started = time.perf_counter()
            try:
                reply, ms = jxa.execute(Finder.bundle, route, {"object": str(target)})
            except jxa.Uncertain:
                return "uncertain", {}, False
            except jxa.Blocked:
                return "blocked", {}, False
            if missing:
                ok = not reply["ok"] and reply.get("error") == "no such object"
            else:
                ok = reply["ok"] and type(reply["value"]) is int and reply["value"] == expected
            ok = ok and before == verify.snapshot(root)
            return ("pass" if ok else "fail"), {
                "ms": ms, "checked_ms": (time.perf_counter() - started) * 1000}, ok

    result = verify.series(observe, lambda: observe(0, missing=True), RUNS)
    if result["cases"].get("negative") == "pass":
        result["cases"]["twin"] = observe(0, twin=True)[0]
    result.update(path=execpath.fingerprint("apple_event", Finder.app_id), adapter=used,
                  variants=min(len(verify.NAMES), result["passed"]))
    return verify.receipt(card, action, route, host, result, "native", plan, "filesystem")


def trial(card, host, plan, runner=runners.run):
    action = card["actions"][0]
    route = action["routes"][0]
    proof = verify.verify(card, action["id"], route["id"], plan, host, RUNS, runner)
    if proof["cases"].get("negative") == "pass":
        implementation = verify.windows_copy if runner is runners.run and route.get(
            "adapter") == "windows.explorer" else runner
        outcome, _, ack = verify.attempt(card, action, route, plan["collision"], implementation)
        proof["cases"]["collision"] = outcome
        proof["ack_reliable"] &= ack
    return proof


def write(folder, name, value):
    with (folder / name).open("x", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False, indent=2)


def result_contract(card, plan):
    """Compare only the effect and outcome actually checked by this fixture."""
    action = card["actions"][0]
    return digest([action["effect"], action.get("on_existing"), action["params"],
                   plan.get("positive", {}).get("expect"), plan.get("oracle")])


def trial_context(host, card, plan):
    """One environment binding for new trials, reuse and read-only review."""
    tool = card["app"]["name"]
    route = card["actions"][0]["routes"][0]
    target = {**host, "app_id": card["app"]["id"]}
    if route["kind"] == "apple_event":
        target.update(**card["compat"]["builds"][0], adapter=jxa.fingerprint())
    if route["kind"] == "adapter":
        from .winapps import files
        target.update(adapters={tool: files.fingerprint(tool)})
    executable = runners.TOOLS[host["platform"]].get(tool)
    code = execpath.fingerprint(route["kind"], *status.apple_app(card, route))
    binary = digest(Path(executable).read_bytes()) if executable and Path(executable).is_file() else None
    checks = [Path(verify.__file__), Path(__file__), Path(__file__).parent / "oracles" /
              ("files.py" if tool == "wc" else "basic.py")]
    pin = digest([target, card, plan, code, binary, RUNS,
                  [digest(path.read_bytes()) for path in checks]])
    return target, code, binary, pin


def compare(out, capabilities=(), *, budget=64, previous=None, runner=runners.run, finder=False):
    """Start a new evidence directory. Re-read prior results, never restamp or dispatch them."""
    need(1 <= budget <= 256, "budget must be 1..256")
    host = local_host()
    wanted = list(dict.fromkeys(capabilities or [k for k, (_, _, platforms) in SCENARIOS.items()
                                                if host["platform"] in platforms]))
    if finder:
        need("file.size" in wanted and host["platform"] == "macos" and runner is runners.run,
             "Finder comparison requires macOS and the native file.size scenario")
        need(jxa.fingerprint(), "Finder comparison needs App Adapters")
    need(set(wanted) <= SCENARIOS.keys(), "unknown capability")
    need(all(host["platform"] in SCENARIOS[k][2] for k in wanted),
         "no reviewed scenario for this platform and capability")
    old = {}
    if previous:
        before = json.loads((Path(previous) / "comparison.json").read_text("utf-8"))
        need(before["format"] == "kb-comparison/1" and not before["uncertain"],
             "previous comparison requires reconciliation")
        old = {r["id"]: r for r in before["trials"] if r.get("qualified")}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    report = {"format": "kb-comparison/1", "host": host, "budget": budget, "spent": 0,
              "uncertain": False, "trials": [], "decisions": {}, "installed": False}
    for capability in wanted:
        winners, scheduled = [], list(candidates(capability, host, finder))
        for card in scheduled:
            key = card["id"]
            tool = card["app"]["name"]
            plan = fixture(capability, tool)
            target, code, binary, pin = trial_context(host, card, plan)
            row = {"id": key, "capability": capability, "tool": tool, "pin": pin,
                   "path": code, "binary": binary, "qualified": False,
                   "result_contract": result_contract(card, plan)}
            report["trials"].append(row)
            write(out, key + ".plan.json", plan)
            write(out, key + ".card.json", card)
            prior = old.get(key)
            if prior and prior["pin"] == pin and runner is runners.run:
                proof = json.loads((Path(previous) / (key + ".receipt.json")).read_text("utf-8"))
                need(digest(proof) == prior["receipt"] and qualified(proof, card, plan, target),
                     "previous receipt does not match")
                row["source"] = "previous"
            elif report["uncertain"] or budget - report["spent"] < RUNS + 2:
                row["source"] = "not_run"
                row["reason"] = "uncertain" if report["uncertain"] else "budget"
                continue
            else:
                write(out, key + ".started.json", {"pin": pin})
                proof = (finder_size(out, card, target, plan) if tool == "Finder"
                         else trial(card, target, plan, runner))
                report["spent"] += proof["runs"] + sum(
                    k in proof["cases"] for k in ("negative", "collision", "twin"))
                row["source"] = "new"
            row.update(receipt=digest(proof), mode=proof["mode"], cases=proof["cases"],
                       qualified=qualified(proof, card, plan, target), utc=proof["utc"])
            write(out, key + ".receipt.json", proof)
            if "uncertain" in proof["cases"].values():
                report["uncertain"] = True
            if row["qualified"]:
                row["checked"] = timings(proof)
                data = package.build(card, [proof])
                with (out / (key + ".kbcard")).open("xb") as file:
                    file.write(data)
                row["package"] = digest(data)
                winners.append(row)
        winners.sort(key=lambda r: (r["checked"]["p95_ms"], r["checked"]["p50_ms"], r["id"]))
        equivalent = len({r["result_contract"] for r in winners}) == 1
        complete = (equivalent and not report["uncertain"] and len(winners) == len(scheduled) >= 2
                    and all(r["source"] != "not_run" for r in report["trials"]
                            if r["capability"] == capability))
        report["decisions"][capability] = {
            "preferred": winners[0]["id"] if complete else None,
            "qualified": [w["id"] for w in winners],
            "sources": sorted({w["source"] for w in winners}),
            "reason": "checked warm p95, then median" if complete else
                      "different effects or result formats" if len(winners) > 1 and not equivalent else
                      "needs two comparable successful routes and a complete budget"}
    write(out, "comparison.json", report)
    return report
