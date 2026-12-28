"""Read the Unity Package Manager manifest without executing project scripts."""
import json
from pathlib import Path


def trial(key, i):
    value = {"name": f"com.example.package{i}", "version": f"1.{i}.0",
             "dependencies": {f"com.example.dep{j}": "1.0.0" for j in range(i)}}[key]
    return {"files": {"package.json": json.dumps({key: value, "extra": i}), "other": "keep"},
            "values": {"source": "package.json", "target": "Found.plist"},
            "expect": [{"file": "Found.plist", "is": "plist_of", "format": "xml", "value": value}]}


dest = Path("cards/macos/unity")
dest.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, key, title, label in [
    ("package-name", "name", "Paketname", "package name"),
    ("package-version", "version", "Paketversion", "package version"),
    ("dependencies", "dependencies", "Abhängigkeiten", "dependencies"),
]:
    de = title + " aus dem Unity Manifest lesen"
    en = "read " + label + " from a Unity manifest"
    actions.append({"id": mode, "capability": "unity." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "plutil",
                                "args": ["-extract", key, "xml1", "-o", "{target}", "{source}"]}]})
    bad = trial(key, 0)
    bad["files"]["package.json"] = '{"other": 1}'
    bad.update(refused=True, expect=[{"file": "Found.plist", "is": "absent"}])
    plan[mode] = {"positive": [trial(key, n) for n in range(1, 6)], "negative": bad}
card = {"format": "kb-appcard/2", "id": "macos.com.unity3d.unityeditor5.x", "version": 1,
        "platform": "macos", "app": {"id": "com.unity3d.UnityEditor5.x", "name": "Unity"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Unity Package Manager built-in package manifests"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
