"""Generate coordinate grids and independent crop checks for CapCut templates."""
import base64
import json
import struct
import zlib
from pathlib import Path


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def pixel(x, y):
    return [x * 3, y * 3, 70]


def trial(n, mode):
    w, h = [(36, 64), (64, 36), (48, 48), (72, 72), (72, 54)][n]
    width, height = {
        "portrait": [(36, 64), (18, 32), (27, 48), (36, 64), (27, 48)],
        "landscape": [(32, 18), (64, 36), (48, 27), (64, 36), (64, 36)],
        "square": [(36, 36), (36, 36), (48, 48), (72, 72), (54, 54)],
    }[mode][n]
    rows = b"".join(b"\0" + b"".join(bytes(pixel(x, y)) for x in range(w)) for y in range(h))
    image = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
             + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    x, y = (w - width) // 2, (h - height) // 2
    return {"files": {"Bild ä.png": {"base64": base64.b64encode(image).decode()}, "other": "keep"},
            "values": {"source": "Bild ä.png", "target": "Crop.png"},
            "expect": [{"file": "Crop.png", "is": "image", "format": "png", "width": width,
                        "height": height, "tol": 3, "pixels": {"0,0": pixel(x, y),
                        f"{width-1},{height-1}": pixel(x + width - 1, y + height - 1)}}]}


folder = Path("cards/macos/capcut")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, ratio in [("portrait", "9:16"), ("landscape", "16:9"), ("square", "1:1")]:
    de = f"PNG für CapCut mittig auf {ratio} zuschneiden"
    en = f"center crop PNG for CapCut to {ratio}"
    actions.append({"id": mode, "capability": "capcut." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "capcut-crop",
                                "stdout": "{target}", "args": [mode, "{source}"]}]})
    negative = trial(0, mode)
    negative["files"]["Bild ä.png"] = "invalid"
    negative.update(refused=True, expect=[{"file": negative["values"]["target"], "is": "absent"}])
    plan[mode] = {"positive": [trial(n, mode) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.lemon.lvoverseas", "version": 1,
        "platform": "macos", "app": {"id": "com.lemon.lvoverseas",
                                     "name": "CapCut"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["CapCut video_template_ratio.json and macOS sips"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
