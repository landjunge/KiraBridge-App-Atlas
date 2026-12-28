"""Inspect Studio One XML data with the system XML reader."""
import json
from pathlib import Path


def trial(mode, i):
    if mode == "template-title":
        out = f' value="Test {i}"'
        xml = f'<DocumentTemplate><Attribute id="Document:Title"{out}/></DocumentTemplate>'
        out = f'<Attribute id="Document:Title"{out}/>'
    else:
        out = f'<Command category="Edit" name="Edit {i}"><Key name="F{i}"/></Command>'
        xml = f'<Commands>{out}<Command name="Other"/></Commands>'
    return {"files": {"source.xml": xml, "other": "keep"},
            "values": {"source": "source.xml", "target": "report.txt"},
            "expect": [{"file": "report.txt", "is": "equals", "text": out + "\n"}]}


dest = Path("cards/macos/studioone")
dest.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en, query in [
    ("template-title", "Titel einer Studio One Songvorlage auslesen",
     "read the title of a Studio One song template",
     'descendant::Attribute[parent::DocumentTemplate and @id="Document:Title" and @value]'),
    ("assigned-keys", "Tastenbelegungen aus einer Studio One Befehlsdatei lesen",
     "read key assignments from a Studio One command file", "descendant::Command[parent::Commands and Key]"),
]:
    actions.append({"id": mode, "capability": "studioone." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "xmllint",
                                "args": ["--nonet", "--xpath", query, "{source}"],
                                "stdout": "{target}"}]})
    bad = trial(mode, 0)
    bad["files"]["source.xml"] = "<Other/>"
    bad.update(refused=True, expect=[{"file": "report.txt", "is": "absent"}])
    plan[mode] = {"positive": [trial(mode, n) for n in range(1, 6)], "negative": bad}
card = {"format": "kb-appcard/2", "id": "macos.com.presonus.studioone2", "version": 1,
        "platform": "macos", "app": {"id": "com.presonus.studioone2", "name": "Studio One 7"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas",
                   "sources": ["Studio One 7 song template and keyboard scheme XML"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
