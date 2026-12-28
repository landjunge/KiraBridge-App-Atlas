"""Check synthetic Python modules without executing them."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("x = 42", "OK"),
        ("def grüße(x):\n    return x\n", "OK"),
        ("x = 1\nif True\n    pass", "SyntaxError line 2"),
        ("return 0", "SyntaxError line 1"),
        ("if (n := 2):\n    pass", "OK"),
    ][n]
    text = result + "\n"
    return {"files": {"Module.py": term, "other": "keep"},
            "values": {"source": "Module.py", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/idle")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "IDLE Python-Modul auf Syntax und Einrückung prüfen"
en = "check Python module syntax and indentation for IDLE"
actions.append({"id": mode, "capability": "idle." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "idle-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Module.py"] = "bad\0input"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.org.python.idle", "version": 1,
        "platform": "macos", "app": {"id": "org.python.IDLE",
                                     "name": "IDLE"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["idlelib/runscript.py"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
