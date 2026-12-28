"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ('PARAM_IN_VU_L', 'In VU L | -44 | 0 | 0.1 | linear'),
        ('PARAM_PREGAIN', 'PreGain | -20 | 20 | 0.1 | linear'),
        ('PARAM_GAIN1', 'Gain1 | 0 | 100 | 1 | linear'),
        ('PARAM_AMP_SELECT', 'AmpSelect | 0 | 1 | 2 | toggle'),
        ('PARAM_FILE_NAME1', 'No scale'),
    ][n]
    return {"files": {"ID.txt": key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{key} | {expected}\n"}]}


folder = Path("cards/macos/prsdallas")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Skalenstatus eines Waves PRS Dallas Parameters nachschlagen"
en = "look up a Waves PRS Dallas parameter scale status"
actions.append({"id": mode, "capability": "prsdallas." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "prssupermodels-scale",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.prs-dallas", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.PRS Dallas",
                                     "name": "PRS Dallas"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves PRS Dallas V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
