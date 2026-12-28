"""Exercise four synthetic controller layers."""
import json
from pathlib import Path


def trial(n):
    rows, data = [], []
    for i in range(4):
        mode, status = (n + i) % 6, n % 2
        channels = [(n + i + t) % 16 for t in range(70)]
        values = [(127 - t + n) % 128 for t in range(70)]
        data.extend([240, 29, 3, 0, 60, i] + channels + values + [0] * 8 + [mode, status, 247])
        controls = {t: [channels[t-1] + 1, values[t-1]] for t in (*range(1, 67), 70)}
        rows.append({"mode": mode, "status": status, "controls": controls})
    term = [" ", "\n", "\t", "  ", "\r\n"][n].join(map(str, data))
    text = json.dumps(rows, ensure_ascii=False) + "\n"
    return {"files": {"Map.iControlsPro": term, "other": "keep"},
            "values": {"source": "Map.iControlsPro", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/icontrols")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "iControls Pro Mapper Kanäle und Werte aller vier Ebenen prüfen"
en = "inspect channels and values of all four iControls Pro Mapper layers"
actions.append({"id": mode, "capability": "icontrols." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "icontrols-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Map.iControlsPro"] = trial(0)["files"]["Map.iControlsPro"][:-3] + "246"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.landjunge.icontrolspromapper", "version": 1,
        "platform": "macos", "app": {"id": "com.landjunge.icontrolspromapper",
                                     "name": "iControls Pro Mapper"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["MappingDocument.swift and ControllerCatalog"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
