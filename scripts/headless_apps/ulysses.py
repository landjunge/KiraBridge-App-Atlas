"""Export Ulysses sheet blocks from Content.xml."""
import json
from pathlib import Path


def trial(mode, i):
    body = f'<string><p>Text {i} &amp; Ü</p><p>Ende</p></string>'
    rules = f'<markup version="{i}"><tag definition="heading" pattern="#"/></markup>'
    out = body if mode == "sheet-body" else rules
    xml = f'<sheet version="1">{rules}{body}</sheet>'
    return {"files": {"source.xml": xml, "other": "keep"},
            "values": {"source": "source.xml", "target": "report.txt"},
            "expect": [{"file": "report.txt", "is": "equals", "text": out + "\n"}]}


dest = Path("cards/macos/ulysses")
dest.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en, query in [
    ("sheet-body", "Strukturierten Inhalt eines Ulysses-Blattes als XML exportieren",
     "export the structured content of a Ulysses sheet as XML",
     "descendant::string[parent::sheet and p]"),
    ("sheet-markup", "Auszeichnungsregeln eines Ulysses-Blattes als XML exportieren",
     "export markup rules of a Ulysses sheet as XML", "descendant::markup[parent::sheet and tag]"),
]:
    actions.append({"id": mode, "capability": "ulysses." + mode, "effect": "write",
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
card = {"format": "kb-appcard/2", "id": "macos.com.ulyssesapp.mac", "version": 1,
        "platform": "macos", "app": {"id": "com.ulyssesapp.mac", "name": "Ulysses"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas",
                   "sources": ["Ulysses Style Preview and Theme Preview Content.xml"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
