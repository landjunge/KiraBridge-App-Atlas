"""Generate isolated test signals to check sample rate, length, pitch and channel count."""
import base64
import io
import json
import math
import struct
import wave
from pathlib import Path


def trial(n, mode):
    source, target = "Input Audio.wav", "Loop.wav"
    hz = 400 + n * 100
    rate = (32000, 44100, 48000, 22050, 16000)[n]
    channels = 1 + n % 2
    data = io.BytesIO()
    with wave.open(data, "wb") as w:
        w.setparams((channels, 2, rate, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i * 2 * math.pi * hz / rate)))
                               * channels for i in range(rate // 10)))
    if mode == "check":
        state = "ready" if rate == 44100 else "rate"
        text = f"RC={state} Rate={rate} Frames={rate//10} Channels={channels} Bits=16\n"
        return {"files": {source: {"base64": base64.b64encode(data.getvalue()).decode()}, "other": "keep"},
                "values": {"source": source, "target": "Report.txt"},
                "expect": [{"file": "Report.txt", "is": "equals", "text": text}]}
    return {"files": {source: {"base64": base64.b64encode(data.getvalue()).decode()}, "other": "keep"},
            "values": {"source": source, "target": target},
            "expect": [{"file": target, "is": "audio", "container": "wav", "codec": "int",
                        "rate": 44100, "bits": 16, "channels": channels, "frames": 4410,
                        "tones": {"0": hz}, "peak": [0.20, 0.28]}]}


folder = Path("cards/macos/boss")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, de, en in [
    ("check", "PCM-WAV für den RC-Import prüfen", "check PCM WAV for RC import"),
    ("convert", "WAV für RC auf 44,1 kHz umwandeln", "convert WAV to 44.1 kHz for RC"),
]:
    actions.append({"id": mode, "capability": "boss." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": {"source": {"type": "input_file", "kind": "file"},
                               "target": {"type": "output_file", "kind": "file"}},
                    "routes": [{"id": "cli", "kind": "cli", "tool": "boss-wave",
                                "stdout": "{target}", "args": [mode, "{source}"]}]})
    negative = trial(0, mode)
    negative["files"]["Input Audio.wav"] = "invalid"
    negative.update(refused=True, expect=[{"file": negative["values"]["target"], "is": "absent"}])
    plan[mode] = {"positive": [trial(n, mode) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.jp.co.roland.boss-tone-studio-for-rc", "version": 1,
        "platform": "macos", "app": {"id": "jp.co.roland.BOSS-TONE-STUDIO-for-RC",
                                     "name": "BOSS TONE STUDIO for RC"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["RC import_dialog.js and instrument.js"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
