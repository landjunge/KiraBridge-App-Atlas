"""Generate isolated test signals to check sample rate, length, pitch and channel count."""
import base64
import io
import json
import math
import struct
import wave
from pathlib import Path


def trial(n):
    source, target = "Input Audio.wav", "Mono.wav"
    hz = 400 + n * 100
    rate = (32000, 44100, 48000, 22050, 16000)[n]
    channels = 1 + n % 2
    data = io.BytesIO()
    with wave.open(data, "wb") as w:
        w.setparams((channels, 2, rate, 0, "NONE", ""))
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i * 2 * math.pi * hz / rate)))
                               * channels for i in range(rate // 10)))
    return {"files": {source: {"base64": base64.b64encode(data.getvalue()).decode()}, "other": "keep"},
            "values": {"source": source, "target": target},
            "expect": [{"file": target, "is": "audio", "container": "wav", "codec": "int",
                        "rate": 16000, "bits": 16, "channels": 1, "frames": 1600,
                        "tones": {"0": hz}, "peak": [0.20, 0.28]}]}


folder = Path("cards/macos/anytrans")
folder.mkdir(exist_ok=True)
de = "WAV in Mono mit 16 kHz und 16 Bit umwandeln"
args = ("-nostdin -n -v error -protocol_whitelist file -f wav -i {source} -map "
        "0:a:0 -map_metadata -1 -ac 1 -ar 16000 -c:a pcm_s16le -f wav {target}")
action = {"id": "wav.mono", "capability": "anytrans.wav.mono", "effect": "write",
          "on_existing": "fail", "title": de, "intents": {"de": [de],
          "en": ["convert WAV to 16 kHz 16-bit mono"]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "anytrans-wav", "args": args.split()}]}
card = {"format": "kb-appcard/2", "id": "macos.com.imobie.anytrans", "version": 1,
        "platform": "macos", "app": {"id": "com.imobie.AnyTrans", "name": "AnyTrans"},
        "compat": {"builds": [{"version": "8.9", "build": "8.9.0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Bundled FFmpeg help"]}}
negative = trial(0)
negative["files"]["Input Audio.wav"] = "invalid"
negative.update(refused=True, expect=[{"file": "Mono.wav", "is": "absent"}])
plan = {"wav.mono": {"positive": [trial(n) for n in range(5)], "negative": negative}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
