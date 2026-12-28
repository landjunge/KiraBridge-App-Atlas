"""Use local markup following the installed Hype index template."""
import json
from pathlib import Path


def trial(n):
    term = '<script src="outside.js"></script>'
    rows = []
    for i in range(1 + n % 2):
        ident = f"document{n}{i}"
        src = ["a.js", "folder/x.js", "Ä.js", "a.js?v=3", "a%20b.js"][n]
        term += f'<div id="{ident}" class="main HYPE_document"><div></div><script src="{src}"></script></div>'
        rows.append({"id": ident, "scripts": [src]})
    text = json.dumps(rows, ensure_ascii=False) + "\n"
    return {"files": {"index.html": term, "other": "keep"},
            "values": {"source": "index.html", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/hype")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "Hype4 Container und Skriptadressen im HTML-Export prüfen"
en = "inspect Hype4 containers and script links in exported HTML"
actions.append({"id": mode, "capability": "hype." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "hype-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["index.html"] = trial(0)["files"]["index.html"] * 2
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.tumult.hype4", "version": 1,
        "platform": "macos", "app": {"id": "com.tumult.Hype4",
                                     "name": "Hype4"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Hype4 IndexTemplate.html"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
