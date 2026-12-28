"""Publish file operations for Image Events using the existing sips plans and native runner.

From the repository root on the matching macOS build:
    python3 scripts/image_events_files.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from appatlas import release  # noqa: E402

# Explicit subset. No metadata or profile edits, no replacement of the input file.
ACTIONS = {
    "get-one-line": ("Bildmaße aus Datei lesen", "read image dimensions from file"),
    "to-jpeg": ("Bild in JPEG umwandeln", "convert image to JPEG"),
    "to-png": ("Bild in PNG umwandeln", "convert image to PNG"),
    "to-tiff": ("Bild in TIFF umwandeln", "convert image to TIFF"),
    "rotate-90": ("Bild um 90 Grad drehen", "rotate image by 90 degrees"),
    "rotate-180": ("Bild um 180 Grad drehen", "rotate image by 180 degrees"),
    "rotate-270": ("Bild um 270 Grad drehen", "rotate image by 270 degrees"),
    "flip-horizontal": ("Bild waagerecht spiegeln", "flip image horizontally"),
    "flip-vertical": ("Bild senkrecht spiegeln", "flip image vertically"),
    "crop-center": ("Bild mittig zuschneiden", "crop image at center"),
    "pad": ("Bild auf Größe auffüllen", "pad image"),
    "resize-max": ("Bild proportional verkleinern", "reduce longest image edge"),
}


def source():
    folder = ROOT / "cards/macos/sips"
    card = json.loads((folder / "card.json").read_text(encoding="utf-8"))
    plans = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    by_id = {a["id"]: a for a in card["actions"]}
    actions = []
    for key, (de, en) in ACTIONS.items():
        a = by_id[key]
        if (a["on_existing"] != "fail" or a["params"]["source"]["type"] != "input_file"
                or a["params"]["target"]["type"] != "output_file"
                or any(r["kind"] != "cli" or r["tool"] != "sips" for r in a["routes"])):
            raise ValueError(key)
        actions.append({**a, "intents": {"de": [de], "en": [en]}})
    card.update(id="macos.com.apple.imageevents.files", version=1, actions=actions,
                app={"id": "com.apple.imageevents", "name": "Image Events (Dateien via sips)"})
    return card, {k: plans[k] for k in ACTIONS}


def main():
    card, plans = source()
    version, build = [subprocess.check_output(["/usr/bin/sw_vers", "-" + arg], text=True).strip()
                      for arg in ("productVersion", "buildVersion")]
    if {"version": version, "build": build} not in card["compat"]["builds"]:
        raise SystemExit("Update the sips test plans for this macOS build first")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for key, data in [("card", card), ("plan", plans)]:
            (folder / (key + ".json")).write_text(json.dumps(data), encoding="utf-8")
        report = release.release(folder, folder / "dist", version, build, runs=5)
        if report["failed"] or report["verified"] != len(ACTIONS):
            raise SystemExit(str(report))
        package = Path(report["package"])
        dist = ROOT / "dist/macos"
        with (dist / package.name).open("xb") as out:
            out.write(package.read_bytes())
        release.sums(dist)
        print(package.name, report["verified"])


if __name__ == "__main__":
    main()
