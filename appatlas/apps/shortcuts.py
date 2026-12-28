"""Shortcuts: only folders with a random name made here. No shortcut is listed or run.

Creation returns a name reference. Verify an existing test folder ID against the CLI,
retaining only the row for that exact generated name.
"""

import subprocess
import time
import uuid

from .. import jxa
from .image_events import running


def translate(route, values):
    command = route["command"]
    if command == "make":
        params = {"class": "folder", "properties": {"name": values["name"]}}
        if "container" in values:
            params["at"] = [{"class": "folder", "name": values["container"]}]
        return command, params
    params = {"object": [{"class": "folder", "name": values["object"]}]}
    if command == "get" and route.get("property") in ("id", "name"):
        params.update(property=route["property"])
    elif command == "set":
        params.update(property=route["property"], value=values["value"])
    elif command not in ("exists", "delete"):
        raise jxa.Blocked(f"{command} is not translated")
    return command, params


def observed(read, expected):
    """Shortcuts can return before the folder change is visible. Repeat only the read."""
    for delay in (0, 0.08, 0.2, 0.4):
        if delay:
            time.sleep(delay)
        value = read()
        if value is expected:
            return True
        if not isinstance(value, bool):
            return False
    return False


class Shortcuts:
    app_id = "com.apple.shortcuts"
    bundle = "/System/Applications/Shortcuts.app"
    classes = ("folder",)
    suffix = ""  # set per run by the robot
    write_oracle = "app_readback"
    excluded = {
        "run": "would run a shortcut", "open": "changes the user's windows",
        "close": "changes the user's windows", "quit": "stops the user's app",
        "print": "would print", "save": "no scenario with a checkable result",
        "count": "would read the user's folders",
        "duplicate": "no scenario", "move": "no scenario",
    }

    def __init__(self):
        self.started = not running("Shortcuts")
        self.own, self.made = set(), []

    def new_name(self):
        name = f"AppAtlas-Test-{uuid.uuid4().hex[:8]}{self.suffix}"
        self.own.add(name)
        return name

    def call(self, operation, name, **params):
        self.guard({"object": name})
        reply = jxa.call(self.bundle, operation,
                         {"object": [{"class": "folder", "name": name}], **params})
        return reply

    def exists(self, name):
        reply = self.call("exists", name)
        if reply.get("error") == "no such object":
            return False
        if not reply["ok"] or not isinstance(reply["value"], bool):
            raise RuntimeError("unreadable folder state")
        return reply["value"]

    def visible(self, name, expected=True):
        return observed(lambda: self.exists(name), expected)

    def make(self):
        name = self.new_name()
        self.made.append(name)
        reply = jxa.call(self.bundle, "make", {"class": "folder", "properties": {"name": name}})
        if not reply["ok"] or not self.visible(name):
            raise RuntimeError(f"could not make a test folder: {reply['error']}")
        return name

    def setup(self):
        self.control = self.make()

    def fresh(self, cls):
        return self.make()

    scratch = fresh

    def missing(self, cls):
        name = f"AppAtlas-Test-missing-{uuid.uuid4().hex[:8]}"
        self.own.add(name)
        return name

    def guard(self, values):
        named = [values[k] for k in ("object", "container", "name") if k in values]
        if any(value not in self.own for value in named):
            raise RuntimeError("not a folder of this test run")

    def snapshot(self):
        return self.exists(self.control)

    def cleanup(self):
        left = []
        for name in self.made:
            if self.exists(name):
                self.call("delete", name)
                if not self.visible(name, False):
                    left.append(name)
        if self.started:
            try:
                subprocess.run(["/usr/bin/osascript", "-e",
                                f'tell application id "{self.app_id}" to quit'],
                               check=True, capture_output=True, timeout=30)
            except (OSError, subprocess.SubprocessError) as exc:
                left.append(f"the app (quit failed: {type(exc).__name__})")
        if left:
            raise RuntimeError(f"left behind: {left}")

    def expected(self, cls, prop, ref):
        self.guard({"object": ref})
        if cls != "folder":
            return None
        if prop == "name":
            return (lambda value: value == ref), "app_readback"
        if prop == "id":
            def matches(value):
                try:
                    uuid.UUID(value)
                except (TypeError, AttributeError, ValueError):
                    return False
                # A folder filter on "shortcuts list" selects its contents. Use --folders
                # instead and never include unrelated names in receipts or diagnostics.
                data = subprocess.run(["/usr/bin/shortcuts", "list", "--folders",
                                       "--show-identifiers"], capture_output=True,
                                      text=True, timeout=15, check=True)
                return data.stdout.splitlines().count(f"{ref} ({value})") == 1

            return matches, "app_readback"
        return None

    def change(self, cls, prop, ref, number):
        if prop != "name":
            return None
        wanted = self.new_name()
        self.made.append(wanted)
        return wanted, lambda: self.visible(wanted) and self.visible(ref, False)

    def scenarios(self):
        route = {"class": "folder"}
        obj = {"object": {"type": "app_object"}}

        def make(number):
            name = self.new_name()
            self.made.append(name)
            return {"name": name}, lambda reply: self.visible(name)

        def delete(number):
            name = self.make()
            return {"object": name}, lambda reply: self.visible(name, False)

        def exists(number):
            return {"object": self.make()}, lambda reply: reply["value"] is True

        return [("make.folder", {**route, "command": "make"}, {"name": {"type": "text"}}, make,
                 "write", "app_readback"),
                ("script.exists.folder", {**route, "command": "exists"}, obj, exists, "read",
                 "app_readback"),
                ("script.delete.folder", {**route, "command": "delete"}, obj, delete,
                 "destructive", "app_readback")]


PROVIDERS = (Shortcuts,)
TRANSLATORS = {Shortcuts.app_id: translate}
