"""Full parse of an app's scripting dictionary, the vendor's own scripting documentation."""

import shutil
import subprocess
from pathlib import Path
from xml.etree import ElementTree


def raw(bundle):
    """`sdef` also resolves included standard suites; fall back to the file in the bundle."""
    if shutil.which("sdef"):
        done = subprocess.run(["sdef", str(bundle)], capture_output=True, timeout=30)
        if done.returncode == 0 and done.stdout.strip():
            return done.stdout
    files = sorted((Path(bundle) / "Contents/Resources").glob("*.sdef"))
    return files[0].read_bytes() if files else None


def parse(data):
    """Returns {"classes": {name: {...}}, "commands": {name: description}}."""
    root = ElementTree.fromstring(data)
    classes, commands = {}, {}
    for command in root.iter("command"):
        if command.get("hidden") != "yes":
            commands[command.get("name")] = command.get("description", "")
    for node in [*root.iter("class"), *root.iter("class-extension")]:
        name = node.get("name") or node.get("extends")
        entry = classes.setdefault(name, {"inherits": None, "properties": {}, "elements": [],
                                          "description": ""})
        entry["inherits"] = node.get("inherits") or entry["inherits"]
        entry["description"] = node.get("description") or entry["description"]
        for prop in node.findall("property"):
            if prop.get("hidden") == "yes":
                continue
            kind = prop.get("type") or "/".join(t.get("type", "?") for t in prop.findall("type"))
            entry["properties"][prop.get("name")] = {
                "type": kind, "writable": prop.get("access", "rw") != "r",
                "description": prop.get("description", "")}
        entry["elements"] += [e.get("type") for e in node.findall("element")]
    return {"classes": classes, "commands": commands}


def properties(dictionary, name):
    """Own and inherited properties of a class."""
    found, seen = {}, set()
    while name and name not in seen:
        seen.add(name)
        entry = dictionary["classes"].get(name)
        if not entry:
            break
        for key, value in entry["properties"].items():
            found.setdefault(key, value)
        name = entry["inherits"]
    return found
