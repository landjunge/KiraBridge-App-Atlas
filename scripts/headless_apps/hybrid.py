"""Cover exact names, numerical IDs and duplicate labels."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("0", "0 | Unison Voices | min 2 | max 8 | unit voices | default 2"),
        ("parta oscillator1 multi", "287 | PartA Oscillator1 Multi | min 0 | max 1 | unit - | default 0"),
        ("PartA Tune", "12 | PartA Tune | min -7 | max 7 | unit cent | default 0"),
        ("300", "300 | PartA Cutoff 2 | min 0 | max 100 | unit % | default 100"),
        ("686", "686 | Morph 4 Ctrl Assign | min 0 | max 1 | unit - | default 0"),
    ][n]
    text = result + "\n"
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/hybrid")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Hybrid VST-Parameter nach Nummer oder eindeutigem Namen nachschlagen"
en = "look up a Hybrid VST parameter by number or unique name"
actions.append({"id": mode, "capability": "hybrid." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "hybrid-info",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "PartA Oscillator1 Mod De"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.hybrid.standalone", "version": 1,
        "platform": "macos", "app": {"id": "com.Hybrid.standalone",
                                     "name": "Hybrid"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Hybrid SYParameters.txt"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
