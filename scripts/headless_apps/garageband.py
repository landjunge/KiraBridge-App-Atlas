"""Synthetic GarageBand alternative metadata."""
import base64
import json
import plistlib
from pathlib import Path


def trial(n):
    count, bpm, num, den, key, mode = [
        (9, 120.0, 4, 4, "C", "major"), (1, 96, 3, 4, "A", "minor"),
        (18, 83.5, 6, 8, "Eb", "major"), (7, 70.0, 5, 4, "G", "minor"),
        (2, 128.0, 7, 8, "C#", "minor")][n]
    rate = 48000 if n % 2 else 44100
    data = {"NumberOfTracks": count, "BeatsPerMinute": bpm, "SampleRate": rate, "SongKey": key,
                "SongGenderKey": mode, "SongSignatureNumerator": num, "SongSignatureDenominator": den,
                "AudioFiles": ["not-in-report"]}
    raw = plistlib.dumps(data, fmt=plistlib.FMT_BINARY if n % 2 else plistlib.FMT_XML)
    term = {"base64": base64.b64encode(raw).decode()}
    text = f"{count} tracks | {rate} Hz | {bpm} BPM | {num}/{den} | {key} {mode}\n"
    return {"files": {"MetaData.plist": term, "other": "keep"},
            "values": {"source": "MetaData.plist", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/garageband")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "info"
de = "GarageBand Spurenanzahl, Abtastrate, Tempo, Takt und Tonart aus MetaData.plist lesen"
en = "read GarageBand track count, sample rate, tempo, meter and key from MetaData.plist"
actions.append({"id": mode, "capability": "garageband." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "band-info",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["MetaData.plist"] = "invalid"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.garageband10", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.garageband10",
                                     "name": "GarageBand"},
        "compat": {"builds": [{"version": "2.2.1", "build": "28906"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["GarageBand factory project metadata"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
