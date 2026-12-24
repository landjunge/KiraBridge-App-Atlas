"""Apple events through the shared library KiraBridge App Adapters.

Atlas has no driver of its own: what it verifies is the code KiraBridge executes. This module
only translates routes and outcomes, and grants exactly the one permission each call needs.
"""

import time
from functools import lru_cache
from pathlib import Path

from .schema import digest

TIMEOUT = 20
# The files whose behaviour a receipt depends on.
USED = ("core.py", "sdef.py", "transport.py", "adapters/apple_events.py",
        "adapters/apple_driver.js")


class Blocked(Exception):
    """Nothing was executed."""


class Uncertain(Exception):
    """Execution started and its outcome is unknown."""


def library():
    try:
        import kirabridge_app_adapters as shared
        from kirabridge_app_adapters import sdef
        from kirabridge_app_adapters.adapters import apple_events
    except ImportError as exc:
        raise Blocked("KiraBridge App Adapters is not installed (see README): "
                      f"{exc.name}") from exc
    return shared, sdef, apple_events


def fingerprint():
    """Identifies the adapter code in use, or None if the library is absent."""
    try:
        shared, _, _ = library()
    except Blocked:
        return None
    root = Path(shared.__file__).parent
    return digest({name: digest((root / name).read_bytes()) for name in USED})


@lru_cache(maxsize=16)
def adapter(bundle):
    shared, _, apple_events = library()
    try:
        return apple_events.AppleEventsAdapter.for_app(bundle)
    except shared.AdapterError as exc:
        raise Blocked(str(exc)) from exc


def adapter_info(bundle):
    used = adapter(str(bundle))
    return {"library": library()[0].__version__, "adapter": used.id, "version": used.version,
            "sha256": fingerprint()}


def dictionary(bundle):
    """The app's scripting dictionary as the shared parser reads it; empty if it has none."""
    shared, sdef, _ = library()
    try:
        data = sdef.load(bundle)
        return sdef.parse(data) if data else {"classes": {}, "commands": {}}
    except shared.AdapterError as exc:
        raise Blocked(str(exc)) from exc


def properties(known, cls):
    return library()[1].inherited(known, cls, "properties")


def call(bundle, operation, params):
    """One adapter operation, once. Returns {"ok", "value", "error"}."""
    shared, _, _ = library()
    used = adapter(str(bundle))
    wanted = used.operations.get(operation)
    if wanted is None:
        raise Blocked(f"adapter has no operation {operation}")
    result = shared.invoke(used, operation, params, timeout=TIMEOUT,
                           grants={shared.permission(used, wanted)})
    text = f"{result.error}: {result.detail}"
    if result.status == "ok":
        value = (result.data or {}).get("value")
        if isinstance(value, dict) and set(value) == {"id"}:
            value = value["id"]  # object references come back as their id
        return {"ok": True, "value": value, "error": None}
    if result.error == "target_missing":
        return {"ok": False, "value": None, "error": "no such object"}
    if result.status == "unknown" or result.error == "timeout" or "-1712" in result.detail:
        raise Uncertain(text)
    if result.status in ("rejected", "unavailable"):
        raise Blocked(text)
    return {"ok": False, "value": None, "error": text}


def launch(bundle):
    """Apple events need a running app; launching does not bring it to the front."""
    call(bundle, "launch", {})


def execute(bundle, route, values):
    """Run one apple_event route. Returns (reply, milliseconds)."""
    apple_events = library()[2]
    start = time.perf_counter()
    reply = None
    # The driver resolves a destination only while acting, so a missing folder would look
    # like an unclear write. Ask first; nothing is dispatched if it is not there.
    if route["command"] in ("make", "move"):
        _, probe = apple_events.from_atlas_route(
            {"command": "exists", "class": "folder"}, {"object": values["container"]})
        present = call(bundle, "exists", probe)
        if not (present["ok"] and present["value"] is True):
            reply = {"ok": False, "value": None, "error": "no such container"}
    if reply is None:
        reply = call(bundle, *apple_events.from_atlas_route(route, values))
    return reply, (time.perf_counter() - start) * 1000
