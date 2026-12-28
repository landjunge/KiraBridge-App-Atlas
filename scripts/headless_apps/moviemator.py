"""Check MovieMator MLT links."""
import json
from pathlib import Path


def trial(n):
    term = '<producer id="clip"><filter/></producer>'
    text = "producer producer=1 playlist=0 track=0 entry=0 filter=1 transition=0 missing=0\n"
    if n:
        term = '<mlt parent="list">' + term + '<playlist id="list">' + '<entry producer="clip"/>' * n
        term += '</playlist><tractor><track producer="absent"/><transition/></tractor></mlt>'
        text = f"mlt producer=1 playlist=1 track=1 entry={n} filter=1 transition=1 missing=1\n"
    return {"files": {"Example.mmp": term, "other": "keep"},
            "values": {"source": "Example.mmp", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/moviemator")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "MovieMator Video Editor Schnittliste und Verweise prüfen"
en = "inspect MovieMator Video Editor timeline and references"
actions.append({"id": mode, "capability": "moviemator." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "moviemator-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Example.mmp"] = "<mlt>"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.macvideostudio.moviemator-free", "version": 1,
        "platform": "macos", "app": {"id": "com.macvideostudio.moviemator-free",
                                     "name": "MovieMator Video Editor"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["MovieMator Video Editor MLT and MMP"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
