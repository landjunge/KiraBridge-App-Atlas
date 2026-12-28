"""Read the component and signature reports of synthetic packages."""
import json
from pathlib import Path


def trial(n):
    plan = json.loads(Path("cards/macos/installer/plan.json").read_text())
    case = plan["payload-files"]["positive"][n]
    name = Path(case["values"]["source"]).stem
    case["expect"] = [{"file": "A/out", "is": "contains", "text": t}
                      for t in ("Not signed", "Not Signed", "notarized?",
                                f"de.example.{name} | 1.0 |", ".pkg |", "KB | /")]
    return case


folder = Path("cards/macos/spkg")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "Signaturstatus und Komponenten mit Suspicious Package prüfen"
en = "inspect signature status and components with Suspicious Package"
actions.append({"id": mode, "capability": "spkg." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "spkg-index",
                            "args": [mode, "{source}"], "stdout": "{target}"}]})
negative = trial(0)
negative["files"][negative["values"]["source"]] = "invalid"
negative.update(refused=True, expect=[{"file": "A/out", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.mothersruin.suspiciouspackageapp", "version": 1,
        "platform": "macos", "app": {"id": "com.mothersruin.SuspiciousPackageApp",
                                     "name": "Suspicious Package"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["spkg command line help"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
