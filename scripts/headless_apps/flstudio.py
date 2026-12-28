"""Synthetic FLP header fixtures without project content."""
import base64
import json
import struct
from pathlib import Path


def trial(n):
    count, ppq = [(1, 24), (2, 48), (7, 96), (12, 192), (300, 480)][n]
    header = struct.pack("<4sIHHH4sI", b"FLhd", 6, 0, count, ppq, b"FLdt", 14)
    block = bytes([199, 12]) + b"20.8.4.2072\x00"
    term = {"base64": base64.b64encode(header + block).decode()}
    text = f"FL Studio 20.8.4.2072 | Channels {count} | PPQ {ppq} | Data bytes 14\n"
    return {"files": {"Project.flp": term, "other": "keep"},
            "values": {"source": "Project.flp", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/flstudio")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "header"
de = "FL Studio Projektkopf mit Version, Kanälen und PPQ lesen"
en = "read FL Studio project version, channels and PPQ"
actions.append({"id": mode, "capability": "flstudio." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "flp-header",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Project.flp"] = "FLhd"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.image-line.flstudio", "version": 1,
        "platform": "macos", "app": {"id": "com.image-line.flstudio",
                                     "name": "FL Studio 20"},
        "compat": {"builds": [{"version": "2.2.1", "build": "28906"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["FL Studio 20 bundled FLhd and FLdt template headers"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
