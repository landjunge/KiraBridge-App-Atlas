"""Apple events through the fixed JXA driver. macOS only."""

import json
import subprocess
import time
from functools import lru_cache
from pathlib import Path

from . import sdef

DRIVER = Path(__file__).with_name("driver.js")
TIMEOUT = 20
# -1743 not permitted, -600 app not running, -1744 consent needed: nothing was executed.
NOT_EXECUTED = (-1743, -1744, -600)


class Blocked(Exception):
    """Nothing was executed."""


class Uncertain(Exception):
    """Execution started and its outcome is unknown."""


def request(payload):
    """Returns (reply dict, milliseconds)."""
    start = time.perf_counter()
    try:
        done = subprocess.run(
            ["/usr/bin/osascript", "-l", "JavaScript", str(DRIVER), json.dumps(payload)],
            capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        raise Uncertain("timeout") from None
    except OSError as exc:
        raise Blocked(str(exc)) from exc
    try:
        reply = json.loads(done.stdout)
    except ValueError:
        raise Uncertain(done.stderr.strip()[:200] or "no reply") from None
    if not reply["ok"] and reply.get("code") in NOT_EXECUTED:
        raise Blocked(reply["error"])
    if not reply["ok"] and reply.get("code") == -1712:
        raise Uncertain("apple event timed out")
    return reply, (time.perf_counter() - start) * 1000


@lru_cache(maxsize=16)
def dictionary(bundle):
    data = sdef.raw(bundle)
    if not data:
        raise Blocked("app has no scripting dictionary")
    return sdef.parse(data)


def execute(bundle, route, values):
    """Run one apple_event route against the installed app at `bundle`."""
    known = dictionary(str(bundle))
    cls, prop = route["class"], route.get("property")
    if cls not in known["classes"]:
        raise Blocked(f"class not in this app's dictionary: {cls}")
    if prop is not None:
        spec = sdef.properties(known, cls).get(prop)
        if not spec or (route["command"] == "set" and not spec["writable"]):
            raise Blocked(f"property not available for {route['command']}: {prop}")
    if route["command"] == "make":
        writable = {n for n, s in sdef.properties(known, cls).items() if s["writable"]}
        unknown = set(values) - {"container", "object", "value"} - writable
        if unknown:
            raise Blocked(f"not writable properties of {cls}: {sorted(unknown)}")
    payload = {"app": str(bundle), "command": route["command"], "class": cls, "property": prop}
    payload.update({k: values[k] for k in ("object", "value", "container") if k in values})
    # Every other parameter is a property of the object to be made.
    extra = {k: v for k, v in values.items() if k not in payload}
    if extra:
        payload["properties"] = extra
    return request(payload)
