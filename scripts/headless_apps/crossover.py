"""Generate real small uncompressed cabinets with different member names and lengths."""
import base64
import json
from pathlib import Path
import struct


def cabinet(name, data):
    entry = struct.pack("<IIHHHH", len(data), 0, 0, 0x5821, 0, 32) + name.encode() + b"\0"
    block = struct.pack("<IHH", 0, len(data), len(data)) + data
    start = 44 + len(entry)
    header = struct.pack("<4sIIIIIBBHHHHH", b"MSCF", 0, start + len(block),
                         0, 44, 0, 3, 1, 1, 1, 0, 1, 0)
    return header + struct.pack("<IHH", start, 1, 0) + entry + block


def trial(n):
    name = ["A.txt", "Example File", "b-3.bin", "test_4.log", "c.5.txt"][n]
    data = b"a" * (1, 3, 10, 255, 512)[n]
    return {"files": {"Sample.cab": {"base64": base64.b64encode(cabinet(name, data)).decode()}, "other": "keep"},
            "values": {"source": "Sample.cab", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": f"{len(data)} B | {name}\n"}]}


folder = Path("cards/macos/crossover")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "list"
de = "CAB-Inhalt mit CrossOver auflisten"
en = "list CAB contents with CrossOver"
actions.append({"id": mode, "capability": "crossover." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "crossover-cab",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Sample.cab"] = "invalid"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.codeweavers.crossover", "version": 1,
        "platform": "macos", "app": {"id": "com.codeweavers.CrossOver",
                                     "name": "CrossOver"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["CrossOver cabextract --help"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
