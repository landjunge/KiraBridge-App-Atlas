"""Small synthetic LUTs and a truncated negative case."""
import json
from pathlib import Path


def trial(n):
    header, rows, shape = [
        ("LUT_1D_SIZE 2", 2, "1D 2"),
        ("LUT_3D_SIZE 2\nLUT_3D_INPUT_RANGE -1 1", 8, "3D 2"),
        ("LUT_1D_SIZE 4\nLUT_3D_SIZE 3", 31, "1D 4 + 3D 3"),
        ('TITLE "Test"\nLUT_1D_SIZE 7\nLUT_1D_INPUT_RANGE 0 2', 7, "1D 7"),
        ("# Shaper\nLUT_1D_SIZE 2\nLUT_1D_SIZE 5", 7, "1D 2 + 1D 5"),
    ][n]
    values = "\n".join(f"{i / rows} 0.123 1e-1" for i in range(rows))
    return {"files": {"Farbe Ä.cube": header + "\n" + values, "other": "keep"},
            "values": {"source": "Farbe Ä.cube", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{shape} | RGB rows {rows}\n"}]}


folder = Path("cards/macos/resolve")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "check"
de = "Cube-LUT für DaVinci Resolve strukturell prüfen"
en = "check Cube LUT structure for DaVinci Resolve"
actions.append({"id": mode, "capability": "resolve." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "resolve-lut",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Farbe Ä.cube"] = "LUT_3D_SIZE 2\n0 0 0"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.blackmagic-design.davinciresolvelite", "version": 1,
        "platform": "macos", "app": {"id": "com.blackmagic-design.DaVinciResolveLite",
                                     "name": "DaVinci Resolve"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Resolve Developer LUT README"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
