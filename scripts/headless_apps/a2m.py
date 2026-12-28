"""Generate isolated test tones and an AUv3 card. Run from repository root."""

import base64
import io
import json
import math
import struct
import wave
from pathlib import Path


def tone(note, stereo):
    data = io.BytesIO()
    with wave.open(data, "wb") as w:
        w.setparams((1 + stereo, 2, 48000, 0, "NONE", ""))
        hz = 440 * 2 ** ((note - 69) / 12)
        w.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(i * 2 * math.pi * hz / 48000)))
                               * (1 + stereo) for i in range(12000)))
    return {"base64": base64.b64encode(data.getvalue()).decode()}


def trial(note, index):
    name = "Test/Ton.wav"
    target = "Test/MIDI.txt"
    values = dict(source=name, target=target, gate=-62 + index, gain=index - 2, velocity=48 + index)
    return {"files": {name: tone(note, index % 2) if note else "invalid", "Test/other": "keep"},
            "values": values,
            "expect": [{"file": target, "is": "contains", "text": f" {kind} {note} "}
                       for kind in ("on", "off")] if note else [{"file": target, "is": "absent"}],
            "refused": not note}


folder = Path("cards/macos/a2m")
folder.mkdir(exist_ok=True)
action = {
    "id": "midi.events", "capability": "a2m.midi.events", "effect": "write", "on_existing": "fail",
    "title": "MIDI-Noten aus WAV als Text speichern (48 kHz, maximal 30 Sekunden)",
    "intents": {"de": ["MIDI-Noten aus WAV als Text speichern"],
                "en": ["save MIDI notes from WAV as text"]},
    "params": {"source": {"type": "input_file", "kind": "file"},
               "target": {"type": "output_file", "kind": "file"},
               "gate": {"type": "integer", "min": -80, "max": 0},
               "gain": {"type": "integer", "min": -24, "max": 6},
               "velocity": {"type": "integer", "min": 0, "max": 100}},
    "routes": [{"id": "cli", "kind": "cli", "tool": "atlas-a2m", "stdout": "{target}",
                "args": ["events", "{source}", "gate={gate}", "input={gain}", "velocity={velocity}"]}]}
card = {"format": "kb-appcard/2", "id": "macos.com.beatbars.a2m-au", "version": 1,
        "platform": "macos", "app": {"id": "com.beatbars.a2m-au", "name": "A2M Audio to MIDI"},
        "compat": {"builds": [{"version": "1.1.0", "build": "1101"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["A2M AUv3 aumi a2mc BBrs"]}}
plan = {"midi.events": {"positive": [trial(n, i) for i, n in enumerate((69, 60, 72, 57, 64))],
                        "negative": trial(0, 0)}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
