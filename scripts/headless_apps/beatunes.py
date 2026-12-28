"""Generate isolated test signals to check sample rate, bit depth and channel count."""
import base64
import io
import json
import math
import struct
import wave
from pathlib import Path


def trial(n):
    source = "Input Audio.wav"
    hz = 400 + n * 100
    rate = (32000, 44100, 48000, 22050, 16000)[n]
    channels = 1 + n % 2
    data = io.BytesIO()
    with wave.open(data, "wb") as w:
        w.setparams((channels, 2, rate, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i * 2 * math.pi * hz / rate)))
                               * channels for i in range(rate // 10)))
    text = f"Rate={rate} Channels={channels} Bits=16\n"
    return {"files": {source: {"base64": base64.b64encode(data.getvalue()).decode()}, "other": "keep"},
            "values": {"source": source, "target": "Report.txt"},
            "expect": [{"file": "Report.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/beatunes")
folder.mkdir(exist_ok=True)
de = "Abtastrate, Kanäle und Bittiefe einer WAV-Datei lesen"
action = {"id": "header", "capability": "beatunes.header", "effect": "write",
          "on_existing": "fail", "title": de, "intents": {"de": [de],
          "en": ["read WAV sample rate, channels and bit depth"]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "beatunes-report",
                      "stdout": "{target}", "args": ["header", "{source}"]}]}
card = {"format": "kb-appcard/2", "id": "macos.com.tagtraum.beatunes", "version": 2,
        "platform": "macos", "app": {"id": "com.tagtraum.beatunes", "name": "beaTunes5"},
        "compat": {"builds": [{"version": "5.2.35", "build": "5.2.35"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Bundled jaudiotagger AudioHeader"]}}
negative = trial(0)
negative["files"]["Input Audio.wav"] = "invalid"
negative.update(refused=True, expect=[{"file": "Report.txt", "is": "absent"}])
plan = {"header": {"positive": [trial(n) for n in range(5)], "negative": negative}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
