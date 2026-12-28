"""Build synthetic .project archives for Shapr3D."""
import base64
import io
import json
import zipfile
from pathlib import Path


def trial(n):
    data = io.BytesIO()
    names = ["workspace"]
    names.extend(f"drawings/{i}.dwg" for i in range(n))
    names.extend(f"drawings/{i}.png" for i in range(n % 2))
    with zipfile.ZipFile(data, "w") as archive:
        for name in names:
            archive.writestr(zipfile.ZipInfo(name), "fixture")
    text = f"files={len(names)} dwg={n} png={n%2}\n"
    term = {"base64": base64.b64encode(data.getvalue()).decode()}
    return {"files": {"Test.shapr": term, "other": "keep"},
            "values": {"source": "Test.shapr", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/shapr3d")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "Shapr3D Projektarchiv prüfen"
en = "inspect Shapr3D project archive"
actions.append({"id": mode, "capability": "shapr3d." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "shapr3d-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Test.shapr"] = "invalid"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.shapr3d.shapr", "version": 1,
        "platform": "macos", "app": {"id": "com.shapr3d.shapr",
                                     "name": "Shapr3D"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Bundled Shapr3D sample project archive layout"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
