"""Check XMP field presence."""
import json
from pathlib import Path


def trial(n):
    term = '<r:RDF xmlns:r="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
    term += 'xmlns:e="http://ns.adobe.com/exif/1.0/" xmlns:d="http://purl.org/dc/elements/1.1/">'
    term += '<r:Description' + (' e:GPSLatitude="QA"' if n & 1 else '') + '>'
    term += ('<d:creator>QA</d:creator>' if n & 2 else '') + ('<d:subject/>' if n == 4 else '')
    term += '</r:Description></r:RDF>'
    text = f"creator={n//2%2} keywords={int(n==4)} rating=0 date=0 latitude={n%2} longitude=0 regions=0\n"
    return {"files": {"Sidecar.xmp": term, "other": "keep"},
            "values": {"source": "Sidecar.xmp", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/mylio")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "Mylio XMP Felder ohne Werte prüfen"
en = "inspect Mylio XMP fields without values"
actions.append({"id": mode, "capability": "mylio." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "mylio-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Sidecar.xmp"] = "<RDF/>"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.mylollc.mylio", "version": 1,
        "platform": "macos", "app": {"id": "mylollc.Mylio",
                                     "name": "Mylio"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Mylio XMP sidecar declarations"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
