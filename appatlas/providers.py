"""Test objects and independent expectations per app.

A provider creates its own objects, says what a property must be without asking the route
under test, and removes what it created. Everything else is derived from the dictionary.

oracle: "filesystem" or "fixture" (the value the harness put there itself) are independent of
the route; "app_readback" asks the same app again in a separate process.
"""

import hashlib
import os
import plistlib
import shutil
import stat
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path
from unicodedata import normalize

from . import jxa


def near(timestamp):
    def match(value):
        try:
            seconds = datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except (AttributeError, ValueError):
            return False
        return abs(seconds - timestamp) <= 2
    return match


def nfc(value):
    """Finder stores some text decomposed; both forms are the same text."""
    return normalize("NFC", value) if isinstance(value, str) else value


def is_(expected):
    return lambda value: type(value) is type(expected) and nfc(value) == nfc(expected)


def xattr(path, name):
    done = subprocess.run(["/usr/bin/xattr", "-px", name, str(path)], capture_output=True,
                          text=True)
    return bytes.fromhex("".join(done.stdout.split())) if done.returncode == 0 else b""


def finder_comment(path):
    data = xattr(path, "com.apple.metadata:kMDItemFinderComment")
    return plistlib.loads(data) if data else ""


def finder_label(path):
    """Finder's label index is stored reversed in the FinderInfo colour bits."""
    info = xattr(path, "com.apple.FinderInfo")
    bits = (info[9] >> 1) & 7 if len(info) > 9 else 0
    return 8 - bits if bits else 0


class Finder:
    app_id = "com.apple.finder"
    bundle = "/System/Library/CoreServices/Finder.app"
    classes = ("file", "folder")
    excluded = {"delete": "would leave test items in the user's Trash",
                "empty": "destructive for the user's Trash", "eject": "affects real volumes",
                "quit": "stops the user's Finder", "open": "changes the user's windows",
                "reveal": "changes the user's windows", "select": "changes the user's selection"}

    def __init__(self, base=None):
        self.base = Path(base or Path.home() / "KiraBridge-Atlas-Test")

    def setup(self):
        self.root = self.base / f"run-{uuid.uuid4().hex[:8]}"
        self.control = self.root / "B" / "Kontrolle.txt"
        self.control.parent.mkdir(parents=True)
        self.control.write_text("Suedlicht 47\n")
        self.count = 0

    def cleanup(self):
        for path in [self.root, *self.root.rglob("*")]:
            if not path.is_symlink():
                os.chflags(path, 0)
        shutil.rmtree(self.root)
        if not any(self.base.iterdir()):
            self.base.rmdir()

    def snapshot(self):
        info = self.control.stat()
        return (self.control.read_bytes(), info.st_mtime_ns, info.st_flags,
                finder_comment(self.control), finder_label(self.control),
                sorted(p.name for p in self.control.parent.iterdir()))

    def fresh(self, cls):
        self.count += 1
        folder = self.root / "A" / f"{cls}-{self.count}"
        folder.mkdir(parents=True)
        if cls == "file":
            target = folder / "Probe-47.txt"
            target.write_text("Nordlicht 47\n" * 3)
        else:
            target = folder / "Ordner-47"
            target.mkdir()
            (target / "inhalt.txt").write_text("Nordlicht 47\n")
        return str(target)

    scratch = fresh  # every Finder object is new anyway

    def missing(self, cls):
        return str(self.root / "A" / "fehlt-47")

    def expected(self, cls, prop, ref):
        path = Path(ref)
        info = path.stat()
        values = {
            "name": lambda: is_(path.name),
            "name extension": lambda: is_(path.suffix[1:]),
            "comment": lambda: is_(finder_comment(path)),
            "label index": lambda: is_(finder_label(path)),
            "locked": lambda: is_(bool(info.st_flags & stat.UF_IMMUTABLE)),
            "URL": lambda: (lambda v: str(v).rstrip("/") == path.as_uri()),
            "creation date": lambda: near(info.st_birthtime),
            "modification date": lambda: near(info.st_mtime),
            "size": lambda: is_(info.st_size) if path.is_file() else None,
            "physical size": lambda: is_(info.st_blocks * 512) if path.is_file() else None,
            "class": lambda: is_("folder" if path.is_dir() else "documentFile"),
        }
        match = values[prop]() if prop in values else None
        return (match, "filesystem") if match else None

    def change(self, cls, prop, ref, number):
        """Returns (new value, check(ref) -> bool, new ref) or None."""
        path = Path(ref)
        suffix = path.suffix
        if prop == "name":
            value = f"Neu-{number}-47{suffix}"
            renamed = path.with_name(value)
            return value, lambda: renamed.exists() and not path.exists()
        if prop == "name extension" and suffix:
            renamed = path.with_suffix(".md")
            return "md", lambda: renamed.exists() and not path.exists()
        if prop == "comment":
            value = f"Atlas {number} Küste"
            return value, lambda: nfc(finder_comment(path)) == value
        if prop == "label index":
            value = 1 + number % 7
            return value, lambda: finder_label(path) == value
        if prop == "locked":
            return True, lambda: bool(path.stat().st_flags & stat.UF_IMMUTABLE)
        return None

    def scenarios(self):
        """Commands beyond get/set: (action id, route, params, prepare(n) -> (values, check))."""
        def digest(path):
            return hashlib.sha256(Path(path).read_bytes()).hexdigest()

        def duplicate(number):
            source = Path(self.fresh("file"))

            def check(_):
                others = [p for p in source.parent.iterdir() if p != source]
                return len(others) == 1 and digest(others[0]) == digest(source)
            return {"object": str(source)}, check

        def move(number):
            source = Path(self.fresh("file"))
            target = source.parent / "ziel"
            target.mkdir()
            wanted = digest(source)
            return ({"object": str(source), "container": str(target)},
                    lambda _: not source.exists() and digest(target / source.name) == wanted)

        def make_folder(number):
            parent = Path(self.fresh("folder"))
            name = f"Angelegt-{number}"
            return ({"container": str(parent), "name": name},
                    lambda _: (parent / name).is_dir())

        def exists(number):
            return {"object": self.fresh("file")}, lambda reply: reply["value"] is True

        obj = {"type": "app_object"}
        return [
            ("script.exists.file", {"command": "exists", "class": "file"}, {"object": obj},
             exists, "read", "filesystem"),
            ("script.duplicate", {"command": "duplicate", "class": "file"}, {"object": obj},
             duplicate, "write", "filesystem"),
            ("script.move", {"command": "move", "class": "file"},
             {"object": obj, "container": obj}, move, "write", "filesystem"),
            ("script.make.folder", {"command": "make", "class": "folder"},
             {"container": obj, "name": {"type": "text"}}, make_folder, "write", "filesystem"),
        ]


class Notes:
    """Works only on folders and notes it created in the default account."""

    app_id = "com.apple.Notes"
    bundle = "/System/Applications/Notes.app"
    classes = ("note", "folder")
    excluded = {"show": "changes the user's windows", "open location": "changes the user's windows",
                "open": "changes the user's windows", "quit": "stops the user's app",
                "print": "would print", "close": "changes the user's windows",
                "save": "no scenario with a checkable file result"}

    def call(self, command, cls, **extra):
        reply, _ = jxa.request({"app": self.bundle, "command": command, "class": cls, **extra})
        if not reply["ok"]:
            raise RuntimeError(f"Notes {command} {cls}: {reply['error']}")
        return reply["value"]

    def get(self, cls, prop, ref):
        return self.call("get", cls, object=ref, property=prop)

    def new_folder(self):
        name = f"AppAtlas-Test-{uuid.uuid4().hex[:6]}"
        done = subprocess.run(
            ["/usr/bin/osascript", "-l", "JavaScript", "-e",
             'function run(a) { const n = Application("Notes"); const f = n.Folder({name: a[0]});'
             " n.defaultAccount().folders.push(f); return f.id() }", name],
            capture_output=True, text=True, timeout=40, check=True)
        ref = done.stdout.strip()
        self.folders.append(ref)
        return ref

    def new_note(self, folder, title, marker):
        ref = self.call("make", "note", container=folder,
                        properties={"body": f"<div><h1>{title}</h1></div><div>{marker}</div>"})
        self.notes.append(ref)
        return ref

    def setup(self):
        self.folders, self.notes, self.count = [], [], 0
        self.started = time.time()
        self.home = self.new_folder()
        self.name = self.get("folder", "name", self.home)
        self.other = self.new_folder()
        # Read trials use objects that no write trial touches.
        self.note = self.new_note(self.home, "Nordlicht 47", "Kuestenprobe-47")
        self.created = time.time()
        self.writable_folder = self.new_folder()
        self.writable_note = self.new_note(self.writable_folder, "Entwurf 47", "Entwurf")
        self.control = self.new_note(self.other, "Suedlicht 47", "Kontrolle-47")

    def cleanup(self):
        left = []
        for ref in self.notes:
            try:
                if self.get("note", "container", ref) in self.folders:
                    self.call("delete", "note", object=ref)
            except RuntimeError:
                pass  # already gone, e.g. removed by the delete trial
        for ref in self.folders:
            try:
                if self.call("exists", "folder", object=ref):
                    self.call("delete", "folder", object=ref)
                if self.call("exists", "folder", object=ref):
                    left.append(ref)
            except RuntimeError as exc:
                left.append(f"{ref}: {exc}")
        if left:
            raise RuntimeError(f"Notes test folders left behind: {left}")

    def snapshot(self):
        return tuple(self.get("note", p, self.control) for p in ("name", "plaintext", "container"))

    def fresh(self, cls):
        return self.note if cls == "note" else self.home

    def scratch(self, cls):
        return self.writable_note if cls == "note" else self.writable_folder

    def missing(self, cls):
        ref = self.fresh(cls)
        return ref.rsplit("/", 1)[0] + "/p99999999"

    def expected(self, cls, prop, ref):
        def between(value):
            """Set while the harness created the note."""
            try:
                seconds = datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
            except (AttributeError, ValueError):
                return False
            return self.started - 2 <= seconds <= self.created + 2

        note = {
            "name": is_("Nordlicht 47"), "id": is_(ref), "container": is_(self.home),
            "plaintext": lambda v: "Kuestenprobe-47" in str(v),
            "body": lambda v: "Kuestenprobe-47" in str(v) and "<div>" in str(v),
            "shared": is_(False), "password protected": is_(False),
            "creation date": between, "modification date": between,
        }
        folder = {"id": is_(ref), "shared": is_(False), "name": is_(getattr(self, "name", None))}
        table = note if cls == "note" else folder
        return (table[prop], "fixture") if prop in table else None

    def change(self, cls, prop, ref, number):
        marker = f"Atlas-{number}-{uuid.uuid4().hex[:4]}"
        if cls == "note" and prop in ("name", "body"):
            value = marker if prop == "name" else f"<div><h1>{marker}</h1></div>"
            read = "name" if prop == "name" else "plaintext"
            return value, lambda: marker in self.get("note", read, ref)
        if cls == "folder" and prop == "name":
            value = f"AppAtlas-Test-{marker}"
            return value, lambda: self.get("folder", "name", ref) == value
        return None

    def scenarios(self):
        def make_note(number):
            marker = f"Neu-{number}-{uuid.uuid4().hex[:4]}"

            def check(reply):
                ref = reply["value"]
                self.notes.append(ref)
                return (self.get("note", "container", ref) == self.home
                        and marker in self.get("note", "plaintext", ref))
            return {"container": self.home, "body": f"<div><h1>{marker}</h1></div>"}, check

        def delete_note(number):
            ref = self.new_note(self.home, f"Loeschen-{number}", "weg")
            return {"object": ref}, lambda _: self.get("note", "container", ref) != self.home

        def move_note(number):
            ref = self.new_note(self.home, f"Umzug-{number}", "umzug")
            return ({"object": ref, "container": self.other},
                    lambda _: self.get("note", "container", ref) == self.other)

        def delete_folder(number):
            ref = self.new_folder()
            return {"object": ref}, lambda _: not self.call("exists", "folder", object=ref)

        def exists(number):
            return {"object": self.note}, lambda reply: reply["value"] is True

        obj, text = {"type": "app_object"}, {"type": "text"}
        return [
            ("script.exists.note", {"command": "exists", "class": "note"}, {"object": obj},
             exists, "read", "fixture"),
            ("script.make.note", {"command": "make", "class": "note"},
             {"container": obj, "body": text}, make_note, "write", "app_readback"),
            ("script.delete.note", {"command": "delete", "class": "note"}, {"object": obj},
             delete_note, "destructive", "app_readback"),
            ("script.move.note", {"command": "move", "class": "note"},
             {"object": obj, "container": obj}, move_note, "write", "app_readback"),
            ("script.delete.folder", {"command": "delete", "class": "folder"}, {"object": obj},
             delete_folder, "destructive", "app_readback"),
        ]


PROVIDERS = {p.app_id: p for p in (Finder, Notes)}
