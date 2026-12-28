"""Check MPC Expansion Builder metadata."""
import json
from pathlib import Path


def trial(n):
    name = f"org.example.pack{n}"
    image = name if n != 1 else "other"
    folder = name if n != 2 else "other"
    term = f'<expansion version="1.0"><identifier>{name}</identifier><title>QA</title>'
    term += f'<manufacturer>Test</manufacturer><version>1.0.{n}</version><type>drum</type>'
    term += f'<img>{image}.jpg</img><directory>{folder}</directory><separator>-</separator></expansion>'
    text = f"{name} v1.0.{n} image_match={n != 1} directory_match={n != 2}\n"
    return {"files": {"Expansion.xml": term, "other": "keep"},
            "values": {"source": "Expansion.xml", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/mpcexpansion")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "MPC Expansion Builder Kennung und Dateinamen prüfen"
en = "inspect MPC Expansion Builder identifier and file names"
actions.append({"id": mode, "capability": "mpcexpansion." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "mpcexpansion-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Expansion.xml"] = "<expansion/>"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.akaipro.mpcv.expansionbuilder", "version": 1,
        "platform": "macos", "app": {"id": "com.akaipro.mpcv.expansionbuilder",
                                     "name": "MPC Expansion Builder"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["MPC Expansion Builder XML 1.0"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
