"""Look up typed fields on the six installed CueMix FX layout pages."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("/mixes name0", "string | /in/fvInCS+0/in/namS"),
        ("/outputs name0", "string | /out/fvOutCS+0/out/namS"),
        ("/channel_dynamics dynEn", "float | /Dinout/fvDIOCS+0/dyn/en"),
        ("/eq eqEn", "float | /Dinout/fvDIOCS+0/eq/en"),
        ("/reverb time", "float | /rev/0/rva/time"),
        ("/inputs name2", "string | /in/fvInCS+2/in/namS"),
    ][n]
    return {"files": {"Query.txt": term, "other": "keep"},
            "values": {"source": "Query.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{term} | {result}\n"}]}


folder = Path("cards/macos/cuemix")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "lookup"
de = "CueMix FX Feld im TouchOSC-Layout suchen"
en = "look up CueMix FX field in TouchOSC layout"
actions.append({"id": mode, "capability": "cuemix." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "cuemix-layout",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Query.txt"] = "/eq dynEn"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(6)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.motu.cuemixfx", "version": 1,
        "platform": "macos", "app": {"id": "com.motu.CueMixFX",
                                     "name": "CueMix FX"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["CueMix FX TouchOSC-iPad.layout_description"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
