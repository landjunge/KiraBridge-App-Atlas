"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ("NEXT_PRESET", "Next | 0 | 1 | 2 | toggle"),
        ("TEMPO", "Tempo | 1 | 300 | 0.1 | linear"),
        ("VU_LEFT", "VU Left | -48.0 | 0.0 | 0.1 | linear"),
        ("KEYBOARD", " | 0 | 127 | 1 | Toggle"),
        ("LOADING", "No scale"),
    ][n]
    return {"files": {"ID.txt": "PARAM_" + key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"PARAM_{key} | {expected}\n"}]}


folder = Path("cards/macos/rhapsody")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Skalenstatus eines Waves Grand Rhapsody Parameters nachschlagen"
en = "look up a Waves Grand Rhapsody parameter scale status"
actions.append({"id": mode, "capability": "rhapsody." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "rhapsody-scale",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.grand-rhapsody", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.Grand Rhapsody",
                                     "name": "Grand Rhapsody"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves Grand Rhapsody V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
