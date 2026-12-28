"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ('GTRAmp PARAM_DRIVE', 'Drive | 0 | 10 | 0.1 | linear'),
        ('GTRStomp PARAM_SLOT1', 'No scale'),
        ('GTRToolRack PARAM_SLOT0', ' | 0 | 100 | 101 | toggle'),
        ('GTRTuner PARAM_BAND1_TYPE_L', 'Type | 0 | 6 | 7 | toggle'),
        ('GTRAmp PARAM_OUT_GAIN', 'Level | -0.1 | 10 | 0.1 | linear'),
    ][n]
    return {"files": {"ID.txt": key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{key} | {expected}\n"}]}


folder = Path("cards/macos/gtr")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Skalenstatus eines Waves GTR 3.5 Parameters nachschlagen"
en = "look up a Waves GTR 3.5 parameter scale status"
actions.append({"id": mode, "capability": "gtr." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "gtr-scale",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.gtr-3.5", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.GTR 3.5",
                                     "name": "GTR 3.5"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves GTR 3.5 V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
