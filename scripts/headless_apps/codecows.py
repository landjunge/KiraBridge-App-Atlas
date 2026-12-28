"""Check line numbers, case folding, whitespace and absent literal strings."""
import json
from pathlib import Path


def trial(n):
    term, result = [
        ("IN LOVE", "97: Cow in love"),
        (" in Water\n", "219: Cow in water"),
        ("Cow walkIng", "1193: Cow walking"),
        ("cow computer", "5136: Cow Computer"),
        ("[Atlas].*ä", "No matches"),
    ][n]
    return {"files": {"Suche ä.txt": term, "other": "keep"},
            "values": {"source": "Suche ä.txt", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": result + "\n"}]}


folder = Path("cards/macos/codecows")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "find"
de = "CodeCows-Katalog durchsuchen und Treffer speichern"
en = "search CodeCows catalog and save matches"
actions.append({"id": mode, "capability": "codecows." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "codecows-find",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Suche ä.txt"] = "  "
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.de.zeezide.cows.codecows", "version": 1,
        "platform": "macos", "app": {"id": "de.zeezide.cows.CodeCows",
                                     "name": "CodeCows"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["CodeCows installed cows.txt"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
