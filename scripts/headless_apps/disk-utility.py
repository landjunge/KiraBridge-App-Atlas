"""Generate small single-file UDIF fixtures from synthetic blocks on macOS."""
import base64
import json
import subprocess
import tempfile
from pathlib import Path


def trial(n):
    mode = ["UDZO", "UDBZ", "UDRO", "ULFO", "UDZO"][n]
    sectors = 128 * (n + 1)
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "raw.img"
        target = Path(work) / "test.dmg"
        source.write_bytes(b"TEST" + bytes(512 * sectors - 4))
        subprocess.run(["/usr/bin/hdiutil", "convert", source, "-format", mode, "-o", target],
                       check=True, timeout=15, capture_output=True)
        data = base64.b64encode(target.read_bytes()).decode()
    return {"files": {"Disk Ä.dmg": {"base64": data}, "other": "keep"},
            "values": {"source": "Disk Ä.dmg", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals",
                        "text": f"{mode} | {sectors} sectors | {sectors * 512} B\n"}]}


folder = Path("cards/macos/disk-utility")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "report"
de = "DMG-Format und Größe ohne Einbinden prüfen"
en = "check DMG format and size without mounting"
actions.append({"id": mode, "capability": "diskutility." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "disk-image-info",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Disk Ä.dmg"] = "invalid"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.diskutility", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.DiskUtility",
                                     "name": "Disk Utility"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["macOS hdiutil imageinfo help"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
