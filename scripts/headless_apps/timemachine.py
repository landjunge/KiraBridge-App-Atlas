"""Generate read-only exclusion checks with a protected output control."""
import json
from pathlib import Path


def trial(n):
    name = f"Prüfung {n} – ß.txt"
    return {"files": {name: "x" * n, "other": "keep"},
            "values": {"source": name, "target": "Report.txt"},
            "expect": [{"file": "Report.txt", "is": "equals", "text": "Included\n"}]}


dest = Path("cards/macos/timemachine")
dest.mkdir(exist_ok=True)
bad = trial(0)
bad["files"]["Report.txt"] = "keep"
bad["expect"][0]["text"] = "keep"
bad["refused"] = True
plan = {"exclusion": {"positive": [trial(n) for n in range(5)], "negative": bad}}
de = "Prüfen, ob Time Machine eine Datei ausschließt"
en = "check whether Time Machine excludes a file"
action = {"id": "exclusion", "capability": "timemachine.exclusion", "effect": "write",
          "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "timemachine-index",
                      "args": ["inspect", "{source}"], "stdout": "{target}"}]}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.backup.launcher", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.backup.launcher", "name": "Time Machine"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["tmutil help isexcluded"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
