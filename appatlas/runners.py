"""Native route execution. A card names a tool; only this reviewed table maps it to a program."""

import os
import subprocess
import sys
import tempfile
import time

from .schema import PLACEHOLDER

TOOLS = {"macos": {"textutil": "/usr/bin/textutil"}, "linux": {}, "windows": {}}
TIMEOUT = 15


class Blocked(Exception):
    """Nothing was executed."""


class Uncertain(Exception):
    """Execution started and its outcome is unknown."""


def run(card, route, values, cwd):
    if route["kind"] != "cli":
        raise Blocked(f"no reviewed runner for route kind {route['kind']}")
    program = TOOLS[card["platform"]].get(route["tool"])
    if not program or not os.path.isfile(program):
        raise Blocked(f"tool not available: {route['tool']}")
    args = [PLACEHOLDER.sub(lambda m: values[m[1]], a) for a in route["args"]]
    env = {k: os.environ[k] for k in ("PATH", "LANG", "SYSTEMROOT") if k in os.environ}
    env.update(HOME=str(cwd), TMPDIR=tempfile.gettempdir())
    start = time.perf_counter()
    try:
        process = subprocess.Popen([program, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as exc:
        raise Blocked(str(exc)) from exc
    metrics = {}
    if sys.platform == "win32":
        try:
            code = process.wait(TIMEOUT)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise Uncertain("timeout") from None
    else:
        while True:
            pid, status, usage = os.wait4(process.pid, os.WNOHANG)
            if pid:
                break
            if time.perf_counter() > start + TIMEOUT:
                process.kill()
                process.wait()
                raise Uncertain("timeout")
            time.sleep(0.002)
        code = process.returncode = os.waitstatus_to_exitcode(status)
        rss = usage.ru_maxrss // 1024 if sys.platform == "darwin" else usage.ru_maxrss
        metrics = {"cpu_ms": round((usage.ru_utime + usage.ru_stime) * 1000, 1),
                   "max_rss_kb": rss}
    metrics["ms"] = (time.perf_counter() - start) * 1000
    if code < 0:
        raise Uncertain("terminated by signal")
    return {"accepted": code == 0, "metrics": metrics}
