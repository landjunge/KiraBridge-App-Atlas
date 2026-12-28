"""Generate Audacity diagnostics and verify results in five output locations."""
import json
from pathlib import Path

from appatlas.verify import NAMES

folder = Path("cards/macos/audacity")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en, result in [
    ("version", "Audacity-Build und Qt-Version auslesen", "read Audacity build and Qt version",
     "Audacity4 4.0.2\nBuild: 263060743\nQt: 6.10.1 (built against 6.10.1)\n"),
    ("nyquist", "Nyquist-Initialisierung prüfen", "check Nyquist initialization",
     "Nyquist initialization passed\n"),
]:
    actions.append({"id": mode, "capability": "audacity." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "audacity-check",
                                "stdout": "{target}", "args": [mode]}]})
    cases = []
    for name in NAMES:
        target = "Report" + name + ".txt"
        cases.append({"files": {"control": "keep"}, "values": {"target": target},
                      "expect": [{"file": target, "is": "equals", "text": result}]})
    negative = {"files": {"report.txt": "keep"}, "values": {"target": "report.txt"},
                "expect": [{"file": "report.txt", "is": "equals", "text": "keep"}], "refused": True}
    plan[mode] = {"positive": cases, "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.org.audacityteam.audacity4", "version": 2,
        "platform": "macos", "app": {"id": "org.audacityteam.audacity4", "name": "Audacity 4"},
        "compat": {"builds": [{"version": "4.0.2", "build": "263060743"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Audacity 4 --help"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
