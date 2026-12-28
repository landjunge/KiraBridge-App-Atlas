"""Read Swift Playground book, chapter and page manifests without executing source."""
import json
from pathlib import Path


def trial(key, i):
    value = {"Chapters": [f"Teil {j}.playgroundchapter" for j in range(1, i + 1)],
             "InitialUserPages": [f"Seite {i}.playgroundpage"],
             "SwiftVersion": f"5.{i}", "Name": f"Seite Ä {i}"}[key]
    return {"files": {"Manifest.plist": json.dumps({key: value, "extra": i}), "other": "keep"},
            "values": {"source": "Manifest.plist", "target": "Found.plist"},
            "expect": [{"file": "Found.plist", "is": "plist_of", "format": "xml", "value": value}]}


dest = Path("cards/macos/playgrounds")
dest.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, key, title, label in [
    ("chapters", "Chapters", "Kapitelliste", "chapter list"),
    ("pages", "InitialUserPages", "Liste der Startseiten", "initial user pages"),
    ("swift-version", "SwiftVersion", "Swift-Version", "Swift version"),
    ("page-name", "Name", "Seitenname", "page name"),
]:
    de = title + " aus dem Swift Playground Manifest lesen"
    en = "read " + label + " from a Swift Playground manifest"
    actions.append({"id": mode, "capability": "playgrounds." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "plutil",
                                "args": ["-extract", key, "xml1", "-o", "{target}", "{source}"]}]})
    bad = trial(key, 0)
    bad["files"]["Manifest.plist"] = '{"other": 1}'
    bad.update(refused=True, expect=[{"file": "Found.plist", "is": "absent"}])
    plan[mode] = {"positive": [trial(key, n) for n in range(1, 6)], "negative": bad}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.playgroundsmac", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.PlaygroundsMac", "name": "Swift Playground"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["BlankWithModules book manifests"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
