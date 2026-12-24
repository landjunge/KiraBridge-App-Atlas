"""Photos: only albums and folders this provider created itself. No media, ever.

Imported media cannot be deleted by script, so nothing is imported and no media item,
selection or library-wide list is addressed.
"""

import uuid

from .. import jxa
from ..providers import is_

SUFFIX = {"album": "/L0/040", "folder": "/L0/020"}


class Photos:
    app_id = "com.apple.Photos"
    bundle = "/System/Applications/Photos.app"
    classes = ("album", "folder")
    write_oracle = "app_readback"
    excluded = {
        **dict.fromkeys(("add", "duplicate", "export"),
                        "needs an imported media item, which no script can delete again"),
        "import": "imported media cannot be deleted by script and would stay in the library",
        **dict.fromkeys(("start slideshow", "stop slideshow", "next slide", "previous slide",
                         "pause slideshow", "resume slideshow"),
                        "needs media and takes over the screen"),
        **dict.fromkeys(("open", "spotlight"), "changes the user's windows"),
        "search": "would return the user's media",
        "count": "no route in the card format",
        "quit": "stops the user's app",
    }

    def __init__(self):
        self.tag = f"AtlasTest{uuid.uuid4().hex[:8]}"
        self.ids, self.fakes = set(), set()
        self.albums, self.folders = [], {}  # folder id -> parent id or None

    def guard(self, values):
        for key in ("object", "container"):
            if key in values and values[key] not in self.ids | self.fakes:
                raise RuntimeError(f"not a test object: {key}")

    def send(self, operation, params):
        return jxa.call(self.bundle, operation, params)

    def chain(self, cls, ref):
        """A nested folder is only found below its parent."""
        self.guard({"object": ref})
        step = {"class": cls, "id": ref}
        parent = self.folders.get(ref)
        return [*self.chain("folder", parent), step] if parent else [step]

    def alive(self, cls, ref, below=None):
        """`exists` answers true for any album id, so ask the object for its own id."""
        path = self.chain(cls, ref)
        if below:
            path = [*self.chain("folder", below), {"class": cls, "id": ref}]
        return self.answers(path, ref)

    def answers(self, path, ref):
        reply = self.send("get", {"object": path, "property": "id"})
        return reply["ok"] and reply["value"] == ref

    def name(self, cls, ref):
        reply = self.send("get", {"object": self.chain(cls, ref), "property": "name"})
        return reply["value"] if reply["ok"] else None

    def register(self, cls, ref, parent=None):
        if not isinstance(ref, str) or not ref.endswith(SUFFIX[cls]):
            raise RuntimeError(f"Photos returned no id for a new {cls}")
        self.ids.add(ref)
        if cls == "album":
            self.albums.append(ref)
        else:
            self.folders[ref] = parent
        return ref

    def new(self, cls, label):
        reply = self.send("make", {"class": cls})
        if not reply["ok"]:
            raise RuntimeError(f"Photos make {cls}: {reply['error']}")
        ref = self.register(cls, reply["value"])
        # Photos ignores a name given to make, so it is set afterwards.
        reply = self.send("set", {"object": self.chain(cls, ref), "property": "name",
                                  "value": f"{self.tag}-{label}"})
        if not reply["ok"]:
            raise RuntimeError(f"Photos name {cls}: {reply['error']}")
        return ref

    def setup(self):
        self.read = {cls: self.new(cls, f"Lesen-{cls}") for cls in self.classes}
        self.writable = {cls: self.new(cls, f"Entwurf-{cls}") for cls in self.classes}
        self.control = {cls: self.new(cls, f"Kontrolle-{cls}") for cls in self.classes}
        self.home = self.new("folder", "Ziel")

    def cleanup(self):
        """A nested folder cannot be deleted by script; it goes with its test parent. So only
        albums and top-level folders are deleted, then every single id is checked."""
        left = []
        nested = [ref for ref, parent in self.folders.items() if parent]
        top = [ref for ref, parent in self.folders.items() if not parent]
        for cls, refs in (("album", self.albums), ("folder", top)):
            for ref in refs:
                try:
                    if self.alive(cls, ref):
                        self.send("delete", {"object": self.chain(cls, ref)})
                    if self.alive(cls, ref):
                        left.append(f"{cls} {ref}")
                except (jxa.Blocked, jxa.Uncertain) as exc:
                    left.append(f"{cls} {ref}: {exc}")
        for ref in nested:
            # Neither below its parent nor moved up to the top level.
            if self.alive("folder", ref) or self.answers([{"class": "folder", "id": ref}], ref):
                left.append(f"folder {ref}")
        if left:
            raise RuntimeError(f"Photos test containers left behind ({self.tag}): {left}")

    def snapshot(self):
        return tuple((self.name(cls, ref), self.alive(cls, ref))
                     for cls, ref in self.control.items())

    def fresh(self, cls):
        return self.read[cls]

    def scratch(self, cls):
        return self.writable[cls]

    def missing(self, cls):
        ref = str(uuid.uuid4()).upper() + SUFFIX.get(cls, SUFFIX["folder"])
        self.fakes.add(ref)
        return ref

    def expected(self, cls, prop, ref):
        # `parent` comes back as a reference the driver cannot turn into an id.
        table = {"id": is_(ref), "name": is_(f"{self.tag}-Lesen-{cls}")}
        return (table[prop], "fixture") if prop in table else None

    def change(self, cls, prop, ref, number):
        if prop != "name":
            return None
        value = f"{self.tag}-{number}-{uuid.uuid4().hex[:4]}"
        return value, lambda: self.name(cls, ref) == value

    def scenarios(self):
        obj = {"type": "app_object"}
        plans = []
        for cls in self.classes:
            def make(number, cls=cls):
                def check(reply):
                    ref = self.register(cls, reply["value"], self.home)
                    return self.alive(cls, ref, below=None if cls == "folder" else self.home)

                return {"container": self.home}, check

            def delete(number, cls=cls):
                ref = self.new(cls, f"Weg-{cls}-{number}")
                return {"object": ref}, lambda _: not self.alive(cls, ref)

            def exists(number, cls=cls):
                return {"object": self.read[cls]}, lambda reply: reply["value"] is True

            plans += [
                (f"script.make.{cls}", {"command": "make", "class": cls},
                 {"container": obj}, make, "write", "app_readback"),
                (f"script.delete.{cls}", {"command": "delete", "class": cls},
                 {"object": obj}, delete, "destructive", "app_readback"),
                (f"script.exists.{cls}", {"command": "exists", "class": cls},
                 {"object": obj}, exists, "read", "fixture"),
            ]
        return plans


PROVIDERS = (Photos,)
