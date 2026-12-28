"""Check synthetic Motion template settings."""
import json
from pathlib import Path


def trial(n):
    row = {"width": 1920 + n, "height": 1080, "duration": 30*(n+1), "frameRate": 30, "NTSC": n % 2}
    term = "<!DOCTYPE ozxmlscene><ozml><scene><sceneSettings>"
    term += "".join(f"<{k}>{v}</{k}>" for k, v in row.items())
    term += "</sceneSettings></scene></ozml>"
    text = json.dumps(row) + "\n"
    return {"files": {"Scene.motn": term, "other": "keep"},
            "values": {"source": "Scene.motn", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/imovie")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "iMovie Motion-Vorlage auf Größe, Dauer und Bildrate prüfen"
en = "inspect iMovie Motion template dimensions, duration and frame rate"
actions.append({"id": mode, "capability": "imovie." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "imovie-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Scene.motn"] = trial(0)["files"]["Scene.motn"].replace("<width>", "<width>1</width><width>")
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.imovieapp", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.iMovieApp",
                                     "name": "iMovie"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["iMovie MotionEffect sceneSettings"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
