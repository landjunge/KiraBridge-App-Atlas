"""Export the local RODE Central device catalog."""
import json
from pathlib import Path


def trial(n):
    devices = [{"name": "Gerät " + str(i), "enabled": i % 2 == 0,
                "features": [{"type": "device", "features": ["deviceDetails"]}]}
               for i in range(n + 1)]
    raw = {"parameters": {"devices": {"defaultValue": {"value": devices}}}, "other": 1}
    return {"files": {"devices.json": json.dumps(raw), "other": "keep"},
            "values": {"source": "devices.json", "target": "Devices.plist"},
            "expect": [{"file": "Devices.plist", "is": "plist_of", "format": "xml",
                        "value": devices}]}


folder = Path("cards/macos/rodecentral")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "export-devices"
de = "Gerätekatalog mit Funktionen aus RODE Central als XML exportieren"
en = "export RODE Central device catalog with features as XML"
actions.append({"id": mode, "capability": "rodecentral." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "plutil",
                            "args": ["-extract", "parameters.devices.defaultValue.value",
                                     "xml1", "-o", "{target}", "{source}"]}]})
negative = trial(0)
negative["files"]["devices.json"] = '{"parameters": {}}'
negative.update(refused=True, expect=[{"file": "Devices.plist", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.rode.rodecentral", "version": 1,
        "platform": "macos", "app": {"id": "com.rode.rodecentral",
                                     "name": "RODE Central"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["RODE Central bundled device catalog structure"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
