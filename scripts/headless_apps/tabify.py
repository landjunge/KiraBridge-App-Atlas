"""Generate indentation cases for three tab widths."""
import json
from pathlib import Path


def trial(mode, width, n):
    tabs = "\t" * (n + 1)
    spaces = " " * (width * (n + 1))
    prefix = "\ufeff" if n == 4 else ""
    end = ["\n", "\r", "\r\n", "\n", "\r\n"][n]
    content = f"Ä{n}  =\t1{end}"
    a, b = (spaces, tabs) if mode == "tabs" else (tabs, spaces)
    return {"files": {"Code.txt": prefix + a + content + a + " x", "other": "keep"},
            "values": {"source": "Code.txt", "target": "Result.txt"},
            "expect": [{"file": "Result.txt", "is": "equals", "text": prefix + b + content + b + " x"}]}


dest = Path("cards/macos/tabify")
dest.mkdir(exist_ok=True)
actions, plan = [], {}
for direction, title in [("tabs", "Tabs"), ("spaces", "Leerzeichen")]:
    for width in (2, 4, 8):
        mode = f"{direction}-{width}"
        de = f"Einrückung in {title} mit Tabbreite {width} umwandeln"
        en = f"convert indentation to {direction} at tab width {width}"
        actions.append({"id": mode, "capability": "tabify." + mode, "effect": "write",
                        "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                        "params": {"source": {"type": "input_file", "kind": "file"},
                                   "target": {"type": "output_file", "kind": "file"}},
                        "routes": [{"id": "cli", "kind": "cli", "tool": "tabify-index",
                                    "args": [mode, "{source}"], "stdout": "{target}"}]})
        bad = trial(direction, width, 0)
        bad["files"]["Code.txt"] = {"base64": "/w=="}
        bad.update(refused=True, expect=[{"file": "Result.txt", "is": "absent"}])
        plan[mode] = {"positive": [trial(direction, width, n) for n in range(5)], "negative": bad}
card = {"format": "kb-appcard/2", "id": "macos.net.homeunix.hio.app.tabifyindents", "version": 1,
        "platform": "macos", "app": {"id": "net.homeunix.hio.app.TabifyIndents", "name": "TabifyIndents"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["TabifyIndents Xcode extension command names"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
