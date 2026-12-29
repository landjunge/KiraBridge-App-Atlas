"""Cover two distinct catalogs and ambiguous names."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("effect:Transition", "effect | Transition | 116"),
        ("motion:Transition", "motion | Transition | 110"),
        ("effect:hair waves", "effect | Hair Waves | 37"),
        ("motion:Sparkle", "motion | Sparkle | 28"),
        ("effect:Coffee", "effect | Coffee | 22"),
    ][n]
    text = result + "\n"
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/videoeraser")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Einträge eines VideoEraser Effekts oder einer Bewegung zählen"
en = "count entries of a VideoEraser effect or motion"
actions.append({"id": mode, "capability": "videoeraser." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "videoeraser-info",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "motion:HALLOWEEN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.polymath.shortvideomaker", "version": 1,
        "platform": "macos", "app": {"id": "polymath.ShortVideoMaker",
                                     "name": "VideoEraser"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["VideoEraser EffectData.json and MotionData.json"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
