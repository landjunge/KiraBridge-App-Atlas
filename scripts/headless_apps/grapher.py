"""Check dimensional disambiguation and template markup."""
import json
from pathlib import Path


def trial(n):
    term, value = [
        ("2D Polar Curve", "|_matrix1x2_{{r};{|_theta_}}=|_matrix1x2_{{};{}}, t=0|_ellipsis_10"),
        ("2d complex curve", "x+iy=|_ellipsis_, t=0|_ellipsis_10"),
        ("2D 1st Order Implicit", "y'=|_ellipsis_, y(0)=|_ellipsis_"),
        ("2D Explicit Cartesian", "|_Delta_|_matrix1x2_{{x};{y}}=|_matrix1x2_{{};{}}"),
        ("3D Explicit Cartesian", "|_Delta_|_matrix1x3_{{x};{y};{z}}=|_matrix1x3_{{};{};{}}"),
    ][n]
    text = value + "\n"
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/grapher")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Grapher Gleichungsvorlage für 2D oder 3D nachschlagen"
en = "look up a 2D or 3D Grapher equation template"
actions.append({"id": mode, "capability": "grapher." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "grapher-form",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "Explicit Cartesian"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.grapher", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.grapher",
                                     "name": "Grapher"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Grapher DefinitionTemplates.plist"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
