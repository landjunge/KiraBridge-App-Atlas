"""Cover exact names, numerical IDs and missing labels."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("0", "0 | Volume | min 0 | max 1 | unit - | default 1"),
        ("mod rate", "44 | Mod Rate | min 0.4 | max 3.2 | unit Hz | default 1.8"),
        ("EQ Level", "24 | EQ Level | min -20 | max 20 | unit dB | default 0"),
        ("90", "90 | Crush Depth | min 16 | max 4 | unit bits | default 10"),
        ("108", "108 | Cab Mix | min 0 | max 100 | unit % | default 100"),
    ][n]
    text = result + "\n"
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/velvet")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Velvet VST-Parameter nach Nummer oder eindeutigem Namen nachschlagen"
en = "look up a Velvet VST parameter by number or unique name"
actions.append({"id": mode, "capability": "velvet." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "velvet-info",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "Mod R"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.velvet.standalone", "version": 1,
        "platform": "macos", "app": {"id": "com.Velvet.standalone",
                                     "name": "Velvet"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Velvet SYParameters.txt"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
