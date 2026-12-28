"""Named profiles with similar hardware IDs, empty controls and an absent model."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        (" cdj-400\n", "Pioneer CDJ-400 | controls 28 | outputs 2"),
        ("DDJ-400", "Pioneer DDJ-400 | controls 317 | outputs 2"),
        ("FLX", "Pioneer DDJ-FLX4 | controls 322 | outputs 2\nPioneer DDJ-FLX6 | controls 726 | outputs 4"),
        ("MP2015", "Rane MP2015 | controls 0 | outputs 0"),
        ("[Atlas].*ä", "No matches"),
    ][n]
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": result + "\n"}]}


folder = Path("cards/macos/djay")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "search"
de = "MIDI-Controllerprofile in djay Pro suchen"
en = "search djay Pro MIDI controller profiles"
actions.append({"id": mode, "capability": "djay." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "djay-mapping",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "  "
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.algoriddim.djay-iphone-free", "version": 1,
        "platform": "macos", "app": {"id": "com.algoriddim.djay-iphone-free",
                                     "name": "djay Pro"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["djay Pro MIDI Mappings and manual"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
