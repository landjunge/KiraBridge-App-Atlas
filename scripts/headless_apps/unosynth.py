"""Export declared UNO Synth Pro controls from a local panel."""
import json
from pathlib import Path


def trial(mode, i):
    kind = ["Label", "JTKLambdaSlider", "JTKLambdaButton", "ComboBox"][i % 4]
    out = f'<{kind} Id="Osc{i}" X="{i}"/>'
    xml = f'<Panel><Other Id="Ignored"/>{out}<Label/></Panel>'
    return {"files": {"source.xml": xml, "other": "keep"},
            "values": {"source": "source.xml", "target": "report.txt"},
            "expect": [{"file": "report.txt", "is": "equals", "text": out + "\n"}]}


dest = Path("cards/macos/unosynth")
dest.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en, query in [
    ("controls", "Bedienelemente eines UNO Synth Pro Panels als XML exportieren",
     "export UNO Synth Pro panel controls as XML",
     "descendant::*[parent::Panel and @Id and (self::JTKLambdaSlider or self::JTKLambdaButton or self::ComboBox or self::Label)]"),
]:
    actions.append({"id": mode, "capability": "unosynth." + mode, "effect": "write",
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
card = {"format": "kb-appcard/2", "id": "macos.com.ikmultimedia.unosynthproeditor", "version": 1,
        "platform": "macos", "app": {"id": "com.ikmultimedia.UNOSynthProEditor", "name": "UNO Synth Pro Editor"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas",
                   "sources": ["UNO Synth Pro Editor panel XML"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
