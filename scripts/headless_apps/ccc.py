"""Local APFS examples for the CCC size report."""
import json
from pathlib import Path


def trial(n):
    name = "Datei ä.txt"
    data = ["", "A", "Ö", "test" * 1024, "a" * 4097][n]
    size = len(data.encode())
    text = f"Logical bytes: {size}\nAllocated bytes: {((size + 4095) // 4096) * 4096}\n"
    return {"files": {name: data, "other": "keep"},
            "values": {"source": name, "target": "Report.txt"},
            "expect": [{"file": "Report.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/ccc")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "sizes"
de = "Dateigröße und belegten Platz mit CCC prüfen"
en = "check file size and allocated bytes with CCC"
actions.append({"id": mode, "capability": "ccc." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "ccc-details",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Report.txt"] = "keep"
negative.update(refused=True, expect=[{"file": "Report.txt", "is": "equals", "text": "keep"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.bombich.ccc", "version": 1,
        "platform": "macos", "app": {"id": "com.bombich.ccc",
                                     "name": "Carbon Copy Cloner"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["ccc v9 --details"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
