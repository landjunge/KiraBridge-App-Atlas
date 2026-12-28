"""Generate structural fixtures from scratch. No bundled sample is redistributed."""
import base64
import io
import json
import zipfile
from pathlib import Path


def trial(n):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr(zipfile.ZipInfo("Manifest.dat"), b"fixture FusionDocType")
        for i in range(n):
            for part in ("Bulk", "Meta"):
                archive.writestr(zipfile.ZipInfo(f"Design{i}/{part}Stream.dat"), b"fixture")
        for i in range(n % 3):
            archive.writestr(zipfile.ZipInfo(f"Asset/Previews/{i}.png"), b"fixture")
    text = f"Design stream pairs={n} PNG previews={n % 3}\n"
    return {"files": {"Design.f3d": {"base64": base64.b64encode(data.getvalue()).decode()},
                      "control": "keep"},
            "values": {"source": "Design.f3d", "target": "Report.txt"},
            "refused": not n,
            "expect": [{"file": "Report.txt", "is": "equals", "text": text}] if n else
                      [{"file": "Report.txt", "is": "absent"}]}


folder = Path("cards/macos/fusion")
folder.mkdir(exist_ok=True)
de = "F3D-Datenstrompaare und PNG-Vorschauen zählen"
action = {"id": "summary", "capability": "fusion.summary", "effect": "write",
          "on_existing": "fail", "title": de,
          "intents": {"de": [de], "en": ["count F3D stream pairs and PNG previews"]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "fusion-report", "stdout": "{target}",
                      "args": ["summary", "{source}"]}]}
card = {"format": "kb-appcard/2", "id": "macos.com.autodesk.fusion360", "version": 1,
        "platform": "macos", "app": {"id": "com.autodesk.fusion360", "name": "Autodesk Fusion 360"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Fusion OfflineTestData F3D layout"]}}
plan = {"summary": {"positive": [trial(n) for n in range(1, 6)], "negative": trial(0)}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
