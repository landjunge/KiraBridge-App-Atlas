"""Export XCFormat configuration lines without launching the Xcode extension."""
import json
from pathlib import Path


def trial(mode, i):
    if mode == "swift-rules":
        name = ["braces", "consecutiveSpaces", "ranges", "elseOnSameLine", "duplicateImports"][i-1]
        out = "- " + name
        data = "rules:\n# - disabled\n" + out + "\noptions:\n  linebreaks: lf\n"
    else:
        out = f"indent_columns = {i}  # number"
        data = "# disabled = 1\n" + out + "\n"
    return {"files": {"config.txt": data, "other": "keep"},
            "values": {"source": "config.txt", "target": "report.txt"},
            "expect": [{"file": "report.txt", "is": "equals", "text": out + "\n"}]}


dest = Path("cards/macos/xcformat")
dest.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en, query in [
    ("swift-rules", "Swift-Regelzeilen einer XCFormat YAML-Datei exportieren",
     "export Swift rule lines from an XCFormat YAML file", "^-[[:blank:]]+[a-zA-Z0-9_]+[[:blank:]]*$"),
    ("assignments", "Uncrustify-Zuweisungen aus XCFormat Konfiguration exportieren",
     "export Uncrustify assignments from an XCFormat configuration", "^[a-zA-Z0-9_]+[[:blank:]]*="),
]:
    actions.append({"id": mode, "capability": "xcformat." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "grep",
                                "args": ["-E", "-e", query, "{source}"],
                                "stdout": "{target}"}]})
    bad = trial(mode, 0)
    bad["files"]["config.txt"] = "# disabled = 1\n"
    bad.update(refused=True, expect=[{"file": "report.txt", "is": "absent"}])
    plan[mode] = {"positive": [trial(mode, n) for n in range(1, 6)], "negative": bad}
card = {"format": "kb-appcard/2", "id": "macos.com.sugarmo.xcformat", "version": 1,
        "platform": "macos", "app": {"id": "com.sugarmo.XCFormat", "name": "XCFormat"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas",
                   "sources": ["XCFormat 1.2.7 swiftformat.yaml and uncrustify.cfg"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
