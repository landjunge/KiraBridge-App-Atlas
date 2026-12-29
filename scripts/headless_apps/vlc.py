"""Verify local libVLC parsing on silent files with five distinct durations."""
import base64
import io
import json
import wave
from pathlib import Path


def trial(n):
    source = "Input Audio.wav"
    data = io.BytesIO()
    with wave.open(data, "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", ""))
        w.writeframes(bytes(3200 * (n + 1)))
    text = f"{100 * (n + 1)} ms\n"
    return {"files": {source: {"base64": base64.b64encode(data.getvalue()).decode()}, "other": "keep"},
            "values": {"source": source, "target": "Report.txt"},
            "expect": [{"file": "Report.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/vlc")
folder.mkdir(exist_ok=True)
de = "Mediendauer mit VLC in Millisekunden lesen"
action = {"id": "duration", "capability": "vlc.duration", "effect": "write",
          "on_existing": "fail", "title": de, "intents": {"de": [de],
          "en": ["read media duration in milliseconds with VLC"]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "vlc-index",
                      "stdout": "{target}", "args": ["inspect", "{source}"]}]}
card = {"format": "kb-appcard/2", "id": "macos.org.videolan.vlc", "version": 1,
        "platform": "macos", "app": {"id": "org.videolan.vlc", "name": "VLC"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["VLC bundled libvlc_media.h local parse and duration"]}}
negative = trial(0)
negative["files"]["Input Audio.wav"] = "invalid"
negative.update(refused=True, expect=[{"file": "Report.txt", "is": "absent"}])
plan = {"duration": {"positive": [trial(n) for n in range(5)], "negative": negative}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
