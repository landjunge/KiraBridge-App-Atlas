"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ('GTRSoloToolRack PARAM_TEMPO', 'Tempo | 40 | 1200 | 0.1 | logarithmic'),
        ('GTRSoloToolRack PARAM_SLOT1', 'No scale'),
        ('GTRSoloToolRack PARAM_SLOT0', ' | 0 | 100 | 101 | toggle'),
        ('GTRSoloToolRack PARAM_OVERSAMPLE', 'HD OvrSmp | 0 | 1 | 2 | toggle'),
        ('GTRSoloToolRack PARAM_OUT_VU_L', 'Gain | -40.0 | 0.0 | 0.1 | linear'),
    ][n]
    return {"files": {"ID.txt": key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{key} | {expected}\n"}]}


folder = Path("cards/macos/gtrsolo")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Skalenstatus eines Waves GTRSolo 3.5 Parameters nachschlagen"
en = "look up a Waves GTRSolo 3.5 parameter scale status"
actions.append({"id": mode, "capability": "gtrsolo." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "gtrsolo-scale",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.gtrsolo-3.5", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.GTRSolo 3.5",
                                     "name": "GTRSolo 3.5"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves GTRSolo 3.5 V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
