"""Check built-in Motion Designer clip durations."""
import json
from pathlib import Path


def trial(n):
    term, ms = [
        ("Afterburner", 2002),
        ("Explode", 2000),
        ("DrawedMask", 2167),
        ("Sunburst", 10067),
        ("Particles_Masked", 10000),
    ][n]
    text = f"{term}: {ms} ms\n"
    return {"files": {"Clip.txt": term, "other": "keep"},
            "values": {"source": "Clip.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/motiondesigner")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "Motion Designer Dauer einzelner oder aller Videoeffekte lesen"
en = "inspect Motion Designer video clip durations by name or all"
actions.append({"id": mode, "capability": "motiondesigner." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "motiondesigner-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Clip.txt"] = "../Smoke"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.de.totalmotion.motiondesigner", "version": 1,
        "platform": "macos", "app": {"id": "de.totalmotion.motiondesigner",
                                     "name": "Motion Designer"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Motion Designer Footage Movies"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
