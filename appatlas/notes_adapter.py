"""Notes through one fixed Apple events script: names instead of ids, one call per action.

Adapter ``macos.notes``. A note is read by its id, its title or a part of the title and changed
only by its id or whole title; several matches change nothing. Folders for new notes default to the default folder of Notes.
"""

import json
import time
from pathlib import Path

from . import script_host
from .schema import digest

ADAPTER = "macos.notes"
DRIVER = Path(__file__).with_name("notes_driver.js")
# operation -> (changes something, parameters)
OPERATIONS = {
    "folders": (False, ()),
    "list": (False, ()),
    "find": (False, ("query",)),
    "read": (False, ("note",)),
    "create": (True, ("text",)),
    "create_in": (True, ("folder", "text")),
    "append": (True, ("note", "text")),
    "replace": (True, ("note", "text")),
    "rename": (True, ("note", "title")),
    "move": (True, ("note", "folder")),
    "delete": (True, ("note",)),
}
FOUND_LIMIT = 25
TEXT_LIMIT = 50000


class Blocked(Exception):
    """Nothing was executed."""


class Uncertain(Exception):
    """Something may have changed and it is unknown what."""


def fingerprint():
    files = (Path(__file__), Path(script_host.__file__), DRIVER)
    return digest(b"".join(f.read_bytes().replace(b"\r\n", b"\n") for f in files))


def check(name, value):
    longest, breaks = (20000, "\n\t") if name == "text" else (500, "")
    if not isinstance(value, str) or not value.strip() or len(value) > longest:
        raise Blocked(f"{name} is empty or longer than {longest} characters")
    if any((ord(c) < 32 and c not in breaks) or ord(c) == 127 for c in value):
        raise Blocked(f"{name} must not contain control characters")


DRIVE = script_host.Driver(DRIVER, timeout=60)


def run(route, values, send=DRIVE):
    begun = time.perf_counter()
    spec = OPERATIONS.get(route.get("operation"))
    if route.get("adapter") != ADAPTER or not spec or set(route["params"]) != set(spec[1]):
        raise Blocked("not a Notes route")
    changes, names = spec
    wanted = {name: values[name] for name in names}
    if isinstance(wanted.get("text"), str):
        wanted["text"] = wanted["text"].replace("\r\n", "\n")
    for name, value in wanted.items():
        check(name, value)
    request = {"operation": route["operation"], "values": wanted, "limit": FOUND_LIMIT,
               "text_limit": TEXT_LIMIT}
    try:
        reply = json.loads(send(request))
    except (OSError, ValueError) as exc:
        if changes:
            raise Uncertain(type(exc).__name__) from None
        raise Blocked(f"notes_unreachable: {type(exc).__name__}") from None
    if reply.pop("changed", False):
        raise Uncertain(str(reply.get("error")))
    reply.setdefault("value", None)
    reply["metrics"] = {"ms": (time.perf_counter() - begun) * 1000}
    return reply
