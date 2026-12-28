"""Exercise the EZmix AU with independent reference settings."""
import json
from pathlib import Path


def trial(n):
    term, text = [
        ("0 0 0 0", "Shape1 0%|Shape2 0%|Output 0%|Input 0%"),
        ("100 100 100 100", "Shape1 100%|Shape2 100%|Output 100%|Input 100%"),
        ("23 45 67 89", "Shape1 23%|Shape2 45%|Output 67%|Input 89%"),
        (" 99 1 0 50 ", "Shape1 99%|Shape2 1%|Output 0%|Input 50%"),
        ("5\n15\n25\n35", "Shape1 5%|Shape2 15%|Output 25%|Input 35%"),
    ][n]
    text = text.replace("|", "\n") + "\n"
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/ezmix")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "check"
de = "EZmix Shape1 Shape2 Output Input in eigener Audio Unit setzen und prüfen"
en = "set and check EZmix Shape1 Shape2 Output Input in a separate audio unit"
actions.append({"id": mode, "capability": "ezmix." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "ezmix-check",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "50 101 0 2"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.toontrack.ezmixhost", "version": 1,
        "platform": "macos", "app": {"id": "com.toontrack.ezmixhost",
                                     "name": "EZmix"},
        "compat": {"builds": [{"version": "2.2.1", "build": "28906"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["auval aufx EZmx Toon 2.2.4"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
