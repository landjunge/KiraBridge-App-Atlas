"""Build synthetic .note archives for Notability."""
import base64
import io
import json
import zipfile
from pathlib import Path


def trial(n):
    data = io.BytesIO()
    names = ["Session.plist", "metadata.plist"]
    names.extend(f"PDFs/{i}.pdf" for i in range(n))
    names.extend(f"Images/{i}.png" for i in range(n % 2))
    with zipfile.ZipFile(data, "w") as archive:
        for name in names:
            archive.writestr(zipfile.ZipInfo("Test/" + name), "fixture")
    text = f"files={len(names)} pdf={n} images={n%2}\n"
    term = {"base64": base64.b64encode(data.getvalue()).decode()}
    return {"files": {"Test.note": term, "other": "keep"},
            "values": {"source": "Test.note", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/notability")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "Notability Notizarchiv prüfen"
en = "inspect Notability note archive"
actions.append({"id": mode, "capability": "notability." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "notability-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Test.note"] = "invalid"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.gingerlabs.notability", "version": 1,
        "platform": "macos", "app": {"id": "com.gingerlabs.Notability",
                                     "name": "Notability"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Bundled Notability Welcome note archive layout"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
