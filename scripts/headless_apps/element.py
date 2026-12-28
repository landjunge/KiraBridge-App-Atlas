"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ("OSC1_OCT", "OSC1_OCT | 0 | 4 | 5 | toggle"),
        ("OSC1_TUNE", "OSC1_TUNE | -12.0 | 12.0 | 1 | linear"),
        ("MOD1_DEST", "OmitFromMap 12"),
        ("MOD6_DEST", "OmitFromMap 17"),
        ("LFO2_TYPE", "No scale"),
    ][n]
    return {"files": {"ID.txt": "PARAM_" + key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"PARAM_{key} | {expected}\n"}]}


folder = Path("cards/macos/element")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Skalenstatus eines Waves Element Parameters nachschlagen"
en = "look up a Waves Element parameter scale status"
actions.append({"id": mode, "capability": "element." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "element-scale",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.element", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.Element",
                                     "name": "Element"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves Element V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
