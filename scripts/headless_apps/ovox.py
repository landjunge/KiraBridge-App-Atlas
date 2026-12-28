"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ('OVox PARAM_MORPH_GAIN', 'CarrInp | -60 | 6 | 0.1 | linear'),
        ('OVox PARAM_PREDICTOR_REL', 'ModRel | 0.1 | 10000.0 | 0.1 | logarithmic'),
        ('OVox PARAM_SAMPLER_START_ABS', 'No scale'),
        ('OVox PARAM_OSC_PRE_GAIN', 'OscPreMix | -60 | 20 | 0.1 | linearRanges 0 500 1000 -> -60 -5 20'),
        ('OVox PARAM_SCALE_DELETE_PRESET', ' | 0 | 1000 | 1001 | toggle'),
    ][n]
    return {"files": {"ID.txt": key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{key} | {expected}\n"}]}


folder = Path("cards/macos/ovox")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Skalenstatus eines Waves OVox Parameters nachschlagen"
en = "look up a Waves OVox parameter scale status"
actions.append({"id": mode, "capability": "ovox." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "ovox-scale",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.ovox", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.OVox",
                                     "name": "OVox"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves OVox V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
