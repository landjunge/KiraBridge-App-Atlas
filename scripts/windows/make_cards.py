"""Writes cards/windows/*/card.json. usage: python -B -m scripts.windows.make_cards"""

import json
from pathlib import Path

ROOT = Path(__file__).parents[2]
BUILD = "26300.10251"
UIA = ("Microsoft Learn: UI Automation control patterns "
       "https://learn.microsoft.com/en-us/windows/win32/WinAuto/uiauto-controlpatternsoverview")


def card(name, app, version, sources, actions):
    data = {"format": "kb-appcard/2", "id": f"windows.{app.lower()}", "version": 1,
            "platform": "windows", "app": {"id": app, "name": name},
            "compat": {"builds": [{"version": version, "build": BUILD}], "archs": ["x86_64"],
                       "locales": ["de"]},
            "layers": [], "actions": actions,
            "origin": {"author": "KiraBridge App Atlas", "sources": sources}}
    folder = ROOT / "cards/windows" / name.split()[-1].lower()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "card.json").write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n",
                                      encoding="utf-8")


def action(ident, title, capability, effect, params, adapter, operation, de, en):
    route = {"id": "uia", "kind": "adapter", "adapter": adapter, "operation": operation,
             "params": {n: "{%s}" % n for n in params}}
    return {"id": ident, "title": title, "capability": capability, "effect": effect,
            "intents": {"de": de, "en": en}, "params": params, "routes": [route]}


TEXT = {"type": "text"}
FILE = {"type": "input_file", "kind": "file"}


def main():
    calc = [("add", "Zwei Zahlen addieren", ["addieren", "plus"], ["add"]),
            ("subtract", "Zahl subtrahieren", ["subtrahieren", "minus"], ["subtract"]),
            ("multiply", "Zwei Zahlen multiplizieren", ["multiplizieren", "mal"], ["multiply"]),
            ("divide", "Zahl dividieren", ["dividieren", "geteilt"], ["divide"]),
            ("square_root", "Quadratwurzel ziehen", ["Wurzel"], ["square root"]),
            ("square", "Zahl quadrieren", ["Quadrat"], ["square"]),
            ("reciprocal", "Kehrwert bilden", ["Kehrwert"], ["reciprocal"])]
    card("Windows Calculator", "Microsoft.WindowsCalculator", "11.2607.0.0",
         ["Microsoft Support: Calculator keyboard shortcuts and modes "
          "https://support.microsoft.com/help/13805", UIA],
         [action(f"math.{op}", title, f"math.{op}", "write",
                 {n: TEXT for n in (("a", "b") if i < 4 else ("a",))},
                 "windows.calculator", op, de, en)
          for i, (op, title, de, en) in enumerate(calc)])
    card("Windows Notepad", "Microsoft.WindowsNotepad", "11.2609.11.0",
         ["Microsoft Support: Help in Notepad "
          "https://support.microsoft.com/en-us/windows/apps/help-in-notepad", UIA],
         [action("file.read_text", "Textdatei im Editor lesen", "file.read_text", "read",
                 {"file": FILE}, "windows.notepad", "read_text",
                 ["Datei lesen", "Text anzeigen"], ["read text file"]),
          action("file.write_text", "Inhalt einer Textdatei ersetzen und speichern",
                 "file.write_text", "write", {"file": FILE, "text": TEXT}, "windows.notepad",
                 "write_text", ["Datei überschreiben", "speichern"], ["replace file text"])])


if __name__ == "__main__":
    main()
