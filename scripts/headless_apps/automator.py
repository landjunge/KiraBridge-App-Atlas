"""Generate paragraph cases with different input text, special characters and duplicate lines."""
import json
from pathlib import Path

folder = Path("cards/macos/automator")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en in [
    ("prefix", "Zeilen mit bestimmtem Anfang auswählen", "select lines starting with text"),
    ("contains", "Zeilen mit Suchtext auswählen", "select lines containing text"),
    ("exclude", "Zeilen mit Suchtext ausschließen", "exclude lines containing text"),
]:
    actions.append({"id": mode, "capability": "automator." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "term": {"type": "text"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "automator-filter",
                                "stdout": "{target}", "args": [mode, "{source}", "{term}"]}]})
    cases = []
    for term in ("Atlas", "Weg 2", "Öl", "A&B", "Kopie"):
        a, b = term + " Anfang", "Mitte " + term
        lines = [a, "Kontrolle", b, a]
        expected = {"prefix": [a, a], "contains": [a, b, a], "exclude": ["Kontrolle"]}[mode]
        cases.append({"files": {"Text.txt": "\n".join(lines), "keep": "control"},
                      "values": {"source": "Text.txt", "target": "Report.txt", "term": term},
                      "expect": [{"file": "Report.txt", "is": "equals", "text": "\n".join(expected)+"\n"}]})
    negative = {"files": {"Text.txt": {"base64": "/w=="}, "keep": "control"},
                "values": {"source": "Text.txt", "target": "Report.txt", "term": "Atlas"},
                "expect": [{"file": "Report.txt", "is": "absent"}], "refused": True}
    plan[mode] = {"positive": cases, "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.automator", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.Automator", "name": "Automator"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["AMBundleAction and Filter Paragraphs"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
