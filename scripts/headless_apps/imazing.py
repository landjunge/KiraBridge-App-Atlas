"""Check built-in iMazing profile manifests."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("Configuration", "General |  | 15"),
        ("ManagedInstalls", "Munki | ManagedInstalls | 56"),
        ("MunkiReport", "MunkiReport | MunkiReport | 12"),
        ("SupportCompanion", "Support Companion | SupportCompanion | 38"),
        ("com.apple.dock", "Dock | com.apple.dock | 39"),
    ][n]
    text = result + "\n"
    return {"files": {"Manifest.txt": term, "other": "keep"},
            "values": {"source": "Manifest.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/imazing")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "iMazing Profilmanifest mit Domäne und Feldanzahl nachschlagen"
en = "inspect iMazing profile manifest domain and field count"
actions.append({"id": mode, "capability": "imazing." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "imazing-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Manifest.txt"] = "../Configuration"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.digidna.imazing3mac", "version": 1,
        "platform": "macos", "app": {"id": "com.DigiDNA.iMazing3Mac",
                                     "name": "iMazing"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["iMazing Profile Editor Manifests"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
