"""Check built-in iTerm color presets."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("Regular", "sRGB #101010 / sRGB #FAFAFA"),
        ("Solarized Dark", "sRGB #839496 / sRGB #002B36"),
        ("Tango Dark", "default #FFFFFF / default #000000"),
        ("Pastel (Dark Background)", "default #BBBBBB / default #000000"),
        ("High Contrast", "sRGB #C7C7C7 / sRGB #000000"),
    ][n]
    text = f"{term}: {result}\n"
    return {"files": {"Preset.txt": term, "other": "keep"},
            "values": {"source": "Preset.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/iterm")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "iTerm Vordergrund und Hintergrund der Farbvorlagen lesen"
en = "inspect iTerm preset foreground and background colors"
actions.append({"id": mode, "capability": "iterm." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "iterm-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Preset.txt"] = "Solarize"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.googlecode.iterm2", "version": 1,
        "platform": "macos", "app": {"id": "com.googlecode.iterm2",
                                     "name": "iTerm"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["iTerm ColorPresets.plist"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
