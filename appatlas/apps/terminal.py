"""Terminal, reading only, and only two windows this run opens itself.

Each window runs a fixed script that records its tty and process id and waits; Terminal names
the tab after the script file. Nothing is typed into any session. Of other windows only the tty is read, to find the own one. Objects are
passed as the shared driver's references, so no translation of its own is needed: a tab has no
identifier and can only be addressed below its window.
"""

import os
import shlex
import signal
import subprocess
import time
import uuid
from pathlib import Path

from .. import discover, jxa
from ..providers import is_
from .image_events import Documents

SECONDS = 240  # how long a test window stays busy


class Terminal(Documents):
    app_id = "com.apple.Terminal"
    bundle = "/System/Applications/Utilities/Terminal.app"
    process = "Terminal"
    extension = "command"
    classes = ()  # only the scenarios below: nothing is read from a session the run did not open
    excluded = {
        "do-script": "runs any code", "get-url": "opens an address",
        "close": "the card standard has no such command", "quit": "would end the user's sessions",
        "print": "would print",
        **{name: "not part of a read-only card" for name in ("open", "save", "count", "delete",
                                                           "duplicate", "exists", "make",
                                                           "move")},
    }

    def setup(self):
        self.root = self.base / f"run-{uuid.uuid4().hex[:8]}"
        self.root.mkdir(parents=True)
        self.test, self.control = self.window("Test"), self.window("Kontrolle")

    def window(self, label):
        title = f"atlas-{label}-{uuid.uuid4().hex[:6]}"
        script, seen = self.root / f"{title}.command", self.root / f"{title}.tty"
        script.write_text("#!/bin/sh\n"
                          "echo 'App Atlas Testfenster'\n"
                          f"echo $$ > {shlex.quote(str(seen) + '.pid')}\n"
                          f"tty > {shlex.quote(str(seen))}\n"
                          f"exec /bin/sleep {SECONDS}\n", encoding="utf-8")
        script.chmod(0o700)
        subprocess.run(["/usr/bin/open", "-g", "-a", "Terminal", str(script)], check=True)
        for _ in range(60):
            if seen.exists() and seen.read_text().strip():
                break
            time.sleep(0.25)
        else:
            raise RuntimeError("the test window did not start")
        tty = seen.read_text().strip()
        pid = int(Path(f"{seen}.pid").read_text())  # kept by exec: this is the sleep
        ident = self.find(tty)
        _, _, shared = jxa.library()
        found = {"id": ident, "tty": tty, "title": script.name, "pid": pid,
                 "window": shared.encode_ref([{"class": "window", "id": ident}]),
                 "tab": shared.encode_ref([{"class": "window", "id": ident},
                                           {"class": "tab", "index": 0}])}
        self.own.update((found["window"], found["tab"]))
        return found

    def find(self, tty):
        reply = jxa.call(self.bundle, "list", {"object": [], "element": "window"})
        if not reply["ok"]:
            raise RuntimeError(f"could not list windows: {reply['error']}")
        for item in reply["value"]:
            ident = item["id"] if isinstance(item, dict) else item
            chain = [{"class": "window", "id": ident}, {"class": "tab", "index": 0}]
            answer = jxa.call(self.bundle, "get", {"object": chain, "property": "tty"})
            if answer["ok"] and answer["value"] == tty:
                return ident
        raise RuntimeError("the test window was not found")

    def read(self, ref, prop):
        _, _, shared = jxa.library()
        reply = jxa.call(self.bundle, "get", {"object": shared.decode_ref(ref), "property": prop})
        return reply["value"] if reply["ok"] else None

    def missing(self, cls):
        _, _, shared = jxa.library()
        chain = [{"class": "window", "id": 999999999}]
        value = shared.encode_ref(chain + ([{"class": "tab", "index": 0}] if cls == "tab" else []))
        self.own.add(value)
        return value

    def scenarios(self):
        test = self.test
        cases = [
            ("window", "name", lambda v: test["title"].removesuffix(".command") in str(v),
             "fixture"),
            ("tab", "tty", is_(test["tty"]), "filesystem"),
            ("tab", "busy", is_(True), "fixture"),
            ("tab", "processes", lambda v: "sleep" in [str(p) for p in v], "fixture"),
            ("tab", "custom title", is_(test["title"]), "fixture"),
        ]
        found = []
        for cls, prop, match, oracle in cases:
            def prepare(number, cls=cls, match=match):
                return {"object": test[cls]}, lambda reply: match(reply["value"])

            found.append((discover.slug("get", cls, prop),
                          {"command": "get", "class": cls, "property": prop},
                          {"object": {"type": "app_object"}}, prepare, "read", oracle))
        return found

    def snapshot(self):
        """Reading must leave the control window as it is."""
        return [self.read(self.control["tab"], prop) for prop in ("tty", "custom title", "busy")]

    def cleanup(self):
        """End only the two own scripts, by their process id; then close their windows."""
        for found in (self.test, self.control):
            try:
                os.kill(found["pid"], signal.SIGTERM)
            except ProcessLookupError:
                pass
        time.sleep(1.5)
        for found in (self.test, self.control):
            _, _, shared = jxa.library()
            chain = shared.decode_ref(found["window"])
            if self.read(found["tab"], "tty") == found["tty"] \
                    and self.read(found["tab"], "busy") is False:
                jxa.call(self.bundle, "command.close", {"direct": {"$object": chain}})
        for path in self.root.iterdir():
            path.unlink()
        self.root.rmdir()
        if not any(self.base.iterdir()):
            self.base.rmdir()


PROVIDERS = (Terminal,)
