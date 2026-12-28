"""Export individual Turtle Beach profile and menu entries."""
import json
from pathlib import Path


def trial(key, n):
    entries = [{"name_item": "Modus " + str(i), "list_sub": ["An", "Aus", "Größe"]}
               for i in range(n + 1)]
    raw = {key: entries, "other": []}
    return {"files": {"Settings.plist": json.dumps(raw), "other": "keep"},
            "values": {"source": "Settings.plist", "target": "Report.plist"},
            "expect": [{"file": "Report.plist", "is": "plist_of", "format": "xml",
                        "value": entries}]}


folder = Path("cards/macos/turtlebeach")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for key in ("i30_surround", "i30", "i60", "i60_withoutmic", "Raptor", "Laser", "Viper",
            "Reight", "Jetta", "S600Xv2", "S600Pv2", "Jaguar"):
    profile = key.startswith("i")
    mode = "export-" + key.lower().replace("_", "-")
    label = key.replace("_", " ")
    de = "Turtle Beach " + ("Profil " if profile else "Menü ") + label + " als XML exportieren"
    en = "export Turtle Beach " + label + (" profile" if profile else " menu") + " as XML"
    actions.append({"id": mode, "capability": "turtlebeach." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "plutil",
                                "args": ["-extract", key,
                                         "xml1", "-o", "{target}", "{source}"]}]})
    negative = trial(key, 0)
    negative["files"]["Settings.plist"] = '{"other": []}'
    negative.update(refused=True, expect=[{"file": "Report.plist", "is": "absent"}])
    plan[mode] = {"positive": [trial(key, n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.turtlebeach.efahformac", "version": 1,
        "platform": "macos", "app": {"id": "com.turtlebeach.efahformac",
                                     "name": "Turtle Beach"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Turtle Beach headset_data.plist and menu_list.plist"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
