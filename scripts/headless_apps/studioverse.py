"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ('Main PARAM_INPUT', ' | -24 | 24 | 0.1 | linear'),
        ('MIDI PARAM_SC_LISTENER', 'SC Listener | 0 | 1 | 2 | toggle'),
        ('Parallel PARAM_ENABLE_SC', 'Enable SC | 0 | 1 | 2 | toggle'),
        ('Xover PARAM_FRQ_SUB_LOW', 'Sub-Low | 20.0 | 20000.0 | 1 | STDFreq'),
        ('Main PARAM_IN_VU_R_CLIPPED', 'No scale'),
    ][n]
    return {"files": {"ID.txt": key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{key} | {expected}\n"}]}


folder = Path("cards/macos/studioverse")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Skalenstatus eines Waves StudioVerse Instruments Parameters nachschlagen"
en = "look up a Waves StudioVerse Instruments parameter scale status"
actions.append({"id": mode, "capability": "studioverse." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "studioverse-scale",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.studioverse-instruments", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.StudioVerse Instruments",
                                     "name": "StudioVerse Instruments"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves StudioVerse Instruments V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
