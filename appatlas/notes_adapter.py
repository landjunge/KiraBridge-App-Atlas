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
    "create_folder": (True, ("name",)),
    "rename_folder": (True, ("folder", "name")),
    "delete_empty_folder": (True, ("folder", "name")),
    "list_folder": (False, ("folder",)),
    "attachments": (False, ("note",)),
    "accounts": (False, ()),
    "folders": (False, ()),
    "list": (False, ()),
    "find": (False, ("query",)),
    "read": (False, ("note",)),
    "create": (True, ("text",)),
    "create_in": (True, ("folder", "text")),
    "append": (True, ("note", "text")),
    "edit": (True, ("note", "old", "new")),
    "replace": (True, ("note", "text")),
    "rename": (True, ("note", "title")),
    "move": (True, ("note", "folder")),
    "delete": (True, ("note",)),
}
# Operations that write a body back; "may_change" accepts losing what Notes does not hand out:
# link addresses, numbering and the ticks of checklists.
FORMATTING = ("append", "edit", "rename")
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
    longest, breaks = (20000, "\n\t") if name in ("text", "old", "new") else (500, "")
    empty = isinstance(value, str) and not value.strip() and name != "new"
    if not isinstance(value, str) or empty or len(value) > longest:
        raise Blocked(f"{name} is empty or longer than {longest} characters")
    if any((ord(c) < 32 and c not in breaks) or ord(c) == 127 for c in value):
        raise Blocked(f"{name} must not contain control characters")


DRIVE = script_host.Driver(DRIVER, timeout=60)


def run(route, values, send=DRIVE):
    begun = time.perf_counter()
    spec = OPERATIONS.get(route.get("operation"))
    extra = {"formatting"} if route.get("operation") in FORMATTING else set()
    if route.get("adapter") != ADAPTER or not spec or set(route["params"]) - extra != set(spec[1]):
        raise Blocked("not a Notes route")
    changes, names = spec
    wanted = {name: values[name] for name in names}
    for name, value in wanted.items():
        if isinstance(value, str):
            wanted[name] = value.replace("\r\n", "\n")
        check(name, wanted[name])
    if extra and values.get("formatting") is not None:
        if values["formatting"] != "may_change":
            raise Blocked("formatting takes only may_change")
        wanted["formatting"] = "may_change"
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
