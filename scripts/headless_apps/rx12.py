"""Check built-in iZotope RX 12 Audio Editor preset structures."""
import json
from pathlib import Path


def trial(n):
    if n < 3:
        term = f'<RXEQ PresetVer="3">{"<Param/>"*n}</RXEQ>'
        text = f"RXEQ v3: {n} Param\n"
    else:
        rows = [{"Type": "Base64", "Value": "e30="}] * n
        term = json.dumps({"actions": {"Type": "Array", "Value": rows}})
        text = f"Module Chain: {n} actions\n"
    return {"files": {"Preset.xml": term, "other": "keep"},
            "values": {"source": "Preset.xml", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/rx12")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "iZotope RX 12 Audio Editor Preset oder Modulkette prüfen"
en = "inspect iZotope RX 12 Audio Editor preset or module chain"
actions.append({"id": mode, "capability": "rx12." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "rx12-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Preset.xml"] = "<RXEQ/>"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.izotope.rx12", "version": 1,
        "platform": "macos", "app": {"id": "com.izotope.RX12",
                                     "name": "iZotope RX 12 Audio Editor"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["iZotope RX 12 Audio Editor Presets"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
