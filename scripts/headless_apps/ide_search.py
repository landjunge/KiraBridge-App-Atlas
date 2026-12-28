"""Generate source lines with distinct task or merge markers."""
import json
import sys
from pathlib import Path

cursor = "--cursor" in sys.argv
vscode = "--vscode" in sys.argv
if cursor and vscode:
    raise SystemExit("select one editor")
folder = Path("cards/macos") / ("vscode" if vscode else "cursor" if cursor else "ide-search")
folder.mkdir(exist_ok=True)
actions, plan = [], {}


def trial(kind, n):
    a, b = ("TODO", "FIXME") if kind == "tasks" else ("<<<<<<<", ">>>>>>>")
    first = f"{a} Prüfung {n}"
    last = f"{b} Lösung {n}"
    source = "control\n" * n + first + "\nbody\n" + last + "\n"
    text = f"{n+1}:{first}\n{n+3}:{last}\n"
    file = "Test Datei.txt"
    return {"files": {file: source, "control": "keep"},
            "values": {"source": file, "target": "report.txt"},
            "expect": [{"file": "report.txt", "is": "equals", "text": text}]}


for kind, mode, de, en in [
    ("tasks", "--no-config -n -F -e TODO -e FIXME {source}", "TODO und FIXME mit Zeilennummern finden",
     "find TODO and FIXME lines"),
    ("conflicts", "--no-config -n -F -e <<<<<<< -e >>>>>>> {source}", "Git-Konfliktmarker finden",
     "find Git conflict markers"),
]:
    actions.append({"id": kind, "capability": "ide." + kind, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "ide-search", "stdout": "{target}",
                                "args": mode.split()}]})
    negative = trial(kind, 0)
    negative["files"][negative["values"]["source"]] = "invalid"
    negative.update(refused=True, expect=[{"file": "report.txt", "is": "absent"}])
    plan[kind] = {"positive": [trial(kind, n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.google.antigravity-ide", "version": 1,
        "platform": "macos", "app": {"id": "com.google.antigravity-ide", "name": "Antigravity IDE"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Bundled ripgrep 13 help"]}}
if cursor:
    card["id"] = "macos.com.todesktop.230313mzl4w4u92"
    card["app"] = {"id": "com.todesktop.230313mzl4w4u92", "name": "Cursor"}
    card["origin"]["sources"] = ["Cursor bundled ripgrep 15.1.0-cursor5 help"]
    for action in actions:
        action["routes"][0]["tool"] = "cursor-search"
        action["title"] = "In Cursor " + action["title"]
        action["intents"] = {"de": [action["title"]], "en": [action["intents"]["en"][0] + " in Cursor"]}
if vscode:
    card["id"] = "macos.com.microsoft.vscode"
    card["app"] = {"id": "com.microsoft.VSCode", "name": "Visual Studio Code"}
    card["origin"]["sources"] = ["Visual Studio Code bundled ripgrep 15.0.0 help"]
    for action in actions:
        action["routes"][0]["tool"] = "vscode-search"
        action["title"] = "In Visual Studio Code " + action["title"]
        action["intents"] = {"de": [action["title"]], "en": [action["intents"]["en"][0] + " in Visual Studio Code"]}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
