"""Fixed reference durations from the installed movie headers."""
import json
from pathlib import Path


def trial(n):
    term, ms = [(1, 110167), (2, 136934), (8, 327400), (9, 65300), (20, 228634)][n]
    text = f"Lesson {term}: {ms} ms\n"
    term = str(term)
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/htmlguide")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "duration"
de = "HTML5 und CSS Laufzeit einer oder aller Lektionen lesen"
en = "read one or all HTML5 and CSS lesson durations"
actions.append({"id": mode, "capability": "htmlguide." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "guide-time",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "21"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.appomator.aom000712", "version": 1,
        "platform": "macos", "app": {"id": "com.appomator.AOM000712",
                                     "name": "HTML5 and CSS QuickLook Guide"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Installed lesson movie headers"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
