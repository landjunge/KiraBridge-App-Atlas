"""Known values from the installed V15 parameter list."""
import json
from pathlib import Path


def trial(n):
    key, expected = [
        ("OUT_GAIN", "Gain | -80 | 12 | 0.1 | linear"),
        ("D_TUNE_FINE", "FineTune | -100 | 100 | 1 | linear"),
        ("D_TUNE_COARSE", "Tune | -24 | 24 | 1 | linear"),
        ("SAMPLER_SWAP", "Swap | 0 | 1 | 2 | toggle"),
        ("SAMPLER_ONSETS_GRAPH", "FormantGraph | 55.0 | 880.0 | 1 | logarithmic"),
    ][n]
    return {"files": {"ID.txt": "PARAM_" + key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"PARAM_{key} | {expected}\n"}]}


folder = Path("cards/macos/cr8")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "Wertebereich eines Waves CR8 Sampler Parameters nachschlagen"
en = "look up a Waves CR8 Sampler parameter range"
actions.append({"id": mode, "capability": "cr8." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "cr8-parameter",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["ID.txt"] = "PARAM_OUT_GAIN_UNKNOWN"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.wavesaudio.cr8-sampler", "version": 1,
        "platform": "macos", "app": {"id": "com.WavesAudio.CR8 Sampler",
                                     "name": "CR8 Sampler"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Waves CR8 Sampler V15 ParamXML"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
