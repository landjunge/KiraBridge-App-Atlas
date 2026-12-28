"""Verify all hint variants and distinguish exact from partial labels."""
import json
from pathlib import Path


def trial(n):
    term, name, ranges = [
        (" pan\n", "Pan", [(-270, 270, 0, "true"), (-85, 85, 0, "true")]),
        ("Global Pan", "Global Pan", [(-270, 270, 0, "true")]),
        ("Zoom", "Zoom", [(10, 50, 10, "false")]),
        ("Gobo Index/Speed", "Gobo Index/Speed", [(0, 360, 0, "false"), (-300, 300, 0, "false")]),
        ("Color Temperature", "Color Temperature", [(2800, 7200, 3200, "false"), (3200, 5600, 3200, "false")]),
    ][n]
    text = "".join(f"ETC default | {name} | hint {i} | min {lo} | max {hi} | initial {v} | bidirectional {b}\n"
                   for i, (lo, hi, v, b) in enumerate(ranges))
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/eos")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "ETC Eos Fixture-Standardwerte offline nachschlagen"
en = "look up ETC Eos fixture defaults offline"
actions.append({"id": mode, "capability": "eos." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "eos-default",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "Global Pa"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.etc.eoswelcomescreen", "version": 1,
        "platform": "macos", "app": {"id": "com.ETC.EosWelcomeScreen",
                                     "name": "Eos Family Welcome Screen"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Eos Family Feature_Defaults.txt 2.0.0.7"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
