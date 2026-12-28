"""Writes the Explorer and Paint cards and their route comparison (measured in the guest,
scripts/windows/bench.ps1). usage: python -B -m scripts.windows.make_more_cards"""

import json
from pathlib import Path

from .make_cards import UIA, action, card

ROOT = Path(__file__).parents[2]
IN = {"type": "input_file", "kind": "file"}
OUT = {"type": "output_file", "kind": "file"}
DIR = {"type": "input_file", "kind": "directory"}
NEWDIR = {"type": "output_file", "kind": "directory"}
TEXT = {"type": "text"}
NUM = {"type": "integer", "min": 1, "max": 20000, "unit": "px"}
POS = {"type": "integer", "min": 0, "max": 20000, "unit": "px"}
# median of three, milliseconds, Windows 11 26300.10251 x86_64
MEASURED = {
    "explorer": {"folder.create": {".NET Directory": 6.7, "Shell NewFolder": 15.9},
                 "file.copy": {".NET File.Copy": 28.3, "Shell CopyHere": 310.8},
                 "file.move": {".NET File.Move": 10.7, "Shell MoveHere": 235.0},
                 "file.rename": {".NET File.Move": 10.7, "Shell MoveHere": 235.0},
                 "file.recycle": {"VisualBasic DeleteFile": 192.4, "Shell recycle bin": 494.4},
                 "folder.list": {".NET DirectoryInfo": 2.6, "Shell Items": 32.3},
                 "folder.open": {"Invoke-Item": 3022, "Shell.Application Open": 3094, "explorer.exe <folder>": 5883},
                 "file.reveal": {"SHOpenFolderAndSelectItems": 4007, "explorer.exe /select": 7649}},
    "paint": {**{a: {"System.Drawing": 66.7, "WPF imaging": 74.8}
                 for a in ("image.rotate_right", "image.flip_horizontal", "image.resize",
                           "image.crop", "image.convert")},
              "image.open": {"mspaint.exe <file>": None}},
}
ROWS = {
    "explorer": [
        ("folder.create", "Ordner anlegen", "create_folder", {"target": NEWDIR}, ["Ordner erstellen"], ["create folder"]),
        ("file.copy", "Datei kopieren", "copy", {"source": IN, "target": OUT}, ["kopieren"], ["copy file"]),
        ("file.move", "Datei verschieben", "move", {"source": IN, "target": OUT}, ["verschieben"], ["move file"]),
        ("file.rename", "Datei umbenennen", "rename", {"file": IN, "name": TEXT}, ["umbenennen"], ["rename file"]),
        ("file.recycle", "Datei in den Papierkorb legen", "recycle", {"file": IN}, ["löschen", "Papierkorb"], ["recycle file"]),
        ("folder.list", "Ordnerinhalt auflisten", "list", {"folder": DIR}, ["Dateien anzeigen"], ["list folder"]),
        ("folder.open", "Ordner im Explorer zeigen", "open_folder", {"folder": DIR}, ["Ordner öffnen"], ["open folder"]),
        ("file.reveal", "Datei im Explorer markieren", "reveal", {"file": IN}, ["Datei zeigen"], ["reveal file"])],
    "paint": [
        ("image.rotate_right", "Bild um 90 Grad nach rechts drehen", "rotate_right", {"source": IN, "target": OUT}, ["Bild drehen"], ["rotate image"]),
        ("image.flip_horizontal", "Bild horizontal spiegeln", "flip_horizontal", {"source": IN, "target": OUT}, ["spiegeln"], ["flip image"]),
        ("image.resize", "Bildgröße ändern", "resize", {"source": IN, "target": OUT, "width": NUM, "height": NUM}, ["skalieren"], ["resize image"]),
        ("image.crop", "Bildausschnitt speichern", "crop", {"source": IN, "target": OUT, "x": POS, "y": POS, "width": NUM, "height": NUM}, ["zuschneiden"], ["crop image"]),
        ("image.convert", "Bild in PNG, BMP oder JPEG speichern", "convert", {"source": IN, "target": OUT}, ["Format ändern"], ["convert image"]),
        ("image.open", "Bild in Paint öffnen", "open", {"file": IN}, ["in Paint öffnen"], ["open in paint"])],
}
APPS = {"explorer": ("Windows Explorer", "Microsoft.Windows.Explorer", "10.0.26100.1421",
                     ["Microsoft Learn: System.IO https://learn.microsoft.com/en-us/dotnet/api/system.io.file",
                      "Microsoft Learn: Shell objects https://learn.microsoft.com/en-us/windows/win32/shell/shell"]),
        "paint": ("Windows Paint", "Microsoft.Paint", "11.2609.441.0",
                  ["Microsoft Learn: System.Drawing https://learn.microsoft.com/en-us/dotnet/api/system.drawing.image", UIA])}


def main():
    for key, (name, app, version, sources) in APPS.items():
        actions = []
        for ident, title, op, params, de, en in ROWS[key]:
            effect = {"recycle": "destructive", "list": "read"}.get(op, "write")
            item = action(ident, title, ident, effect, params, f"windows.{key}", op, de, en)
            if any(s["type"] == "output_file" for s in params.values()):
                item["on_existing"] = "fail"
            actions.append(item)
        card(name, app, version, sources, actions)
        (ROOT / f"cards/windows/{key}/candidates.json").write_text(json.dumps(
            {"unit": "ms, median of 3; null: single documented route, not compared",
             "not_measured": "driving the app window with UI Automation", "actions": MEASURED[key]},
            indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
