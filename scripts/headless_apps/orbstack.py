"""Check read-only OrbStack queries."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("version", "Version: 2.3.1 (2030100)"),
        ("help clone", "Make a copy of an existing machine."),
        ("help create", "Create a new machine with the specified distribution."),
        ("help import", "Import a machine from a file."),
        ("help export", "Export a machine to a file."),
    ][n]
    text = result + "\n"
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/orbstack")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "OrbStack Status Version oder Befehlshilfe lesen"
en = "read OrbStack status version or command help"
actions.append({"id": mode, "capability": "orbstack." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "orbstack-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "reset"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.dev.kdrag0n.macvirt", "version": 1,
        "platform": "macos", "app": {"id": "dev.kdrag0n.MacVirt",
                                     "name": "OrbStack"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["orbctl help and version"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
