"""Exercise the Heat Up 3 AU with independent reference settings."""
import json
from pathlib import Path


def trial(n):
    term, text = [
        ("0 0 0 0", "Attack 0%|Decay 0%|Sustain 0%|Release 0%"),
        ("100 100 100 100", "Attack 100%|Decay 100%|Sustain 100%|Release 100%"),
        ("23 45 67 89", "Attack 23%|Decay 45%|Sustain 67%|Release 89%"),
        (" 99 1 0 50 ", "Attack 99%|Decay 1%|Sustain 0%|Release 50%"),
        ("5\n15\n25\n35", "Attack 5%|Decay 15%|Sustain 25%|Release 35%"),
    ][n]
    text = text.replace("|", "\n") + "\n"
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/heatup")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "check"
de = "Heat Up 3 Attack Decay Sustain Release in eigener Audio Unit setzen und prüfen"
en = "set and check Heat Up 3 Attack Decay Sustain Release in a separate audio unit"
actions.append({"id": mode, "capability": "heatup." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "heatup-check",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "50 101 0 2"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.initialaudio.heatup3", "version": 1,
        "platform": "macos", "app": {"id": "com.initialaudio.HeatUp3",
                                     "name": "Heat Up 3"},
        "compat": {"builds": [{"version": "2.2.1", "build": "28906"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["auval aumu Het3 Iaud 3.6.3"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
