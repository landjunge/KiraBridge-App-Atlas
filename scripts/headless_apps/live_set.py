"""Generate structural fixtures from scratch. No vendor project or musical material."""

import base64
import gzip
import json
from pathlib import Path


def source(xml):
    return {"base64": base64.b64encode(gzip.compress(xml.encode(), mtime=0)).decode()}


def trial(kind, n):
    tracks = "<MidiTrack/>" * n + "<ReturnTrack/>" + "<AudioTrack/>" * (5-n)
    scenes = "<Scene/>" * (n + 1)
    xml = (f'<Ableton MinorVersion="12.0_12049"><LiveSet><Tracks>{tracks}</Tracks>'
           f'<Scenes>{scenes}</Scenes><MainTrack><DeviceChain><Mixer><Tempo>'
           f'<Manual Value="{100+n}" /></Tempo></Mixer></DeviceChain></MainTrack>'
           '<Other><Manual Value="100" /></Other></LiveSet></Ableton>')
    target = "Set/out.als" if kind == "tempo" else "Set/report.txt"
    values = {"source": "Set/example.als", "target": target}
    if kind == "tempo":
        values["bpm"] = [20, 91, 128, 222, 999][n]
        expected = {"is": "gzip_of", "text": xml.replace(f'Value="{100+n}"',
                                                          f'Value="{values["bpm"]}"', 1)}
    else:
        expected = {"is": "equals", "text": f"MidiTrack={n} AudioTrack={5-n} ReturnTrack=1 "
                    f"GroupTrack=0 Scene={n+1} BPM={100+n}\n"}
    return {"files": {"Set/example.als": source(xml), "Set/keep": "keep"},
            "values": values, "expect": [{"file": target, **expected}]}


folder = Path("cards/macos/live-set")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for kind, de, en in [
    ("summary", "Spuren, Szenen und Grundtempo eines Live-Sets lesen",
     "read track counts, scenes and manual tempo from a Live Set"),
    ("tempo", "Live-Set mit neuem Grundtempo als Kopie speichern",
     "save a Live Set copy with a new manual tempo"),
]:
    params = {"source": {"type": "input_file", "kind": "file"},
              "target": {"type": "output_file", "kind": "file"}}
    args = [kind, "{source}"]
    if kind == "tempo":
        params["bpm"] = {"type": "integer", "min": 20, "max": 999}
        args.append("{bpm}")
    actions.append({"id": kind, "capability": "liveset." + kind, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": params, "routes": [{"id": "cli", "kind": "cli",
                    "tool": "atlas-liveset", "stdout": "{target}", "args": args}]})
    negative = trial(kind, 0)
    negative["files"]["Set/example.als"] = source("<Other/>")
    negative.update(refused=True, expect=[{"file": negative["values"]["target"], "is": "absent"}])
    plan[kind] = {"positive": [trial(kind, n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.ableton.live", "version": 1,
        "platform": "macos", "app": {"id": "com.ableton.live", "name": "Ableton Live 12 Suite"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Live 12 DefaultLiveSet schema"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
