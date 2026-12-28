"""Check MAMP upload limits."""
import json
from pathlib import Path


def trial(n):
    term = f"[PHP]\nupload_max_filesize = 3K\npost_max_size={n+1}k\nmemory_limit=1M ; QA\n"
    relation = ["below", "below", "equal", "above", "above"][n]
    text = f"bytes: upload=3072 post={(n+1)*1024} memory=1048576 post_vs_upload={relation}\n"
    return {"files": {"php.ini": term, "other": "keep"},
            "values": {"source": "php.ini", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/mamp")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "MAMP Upload und POST Limits in php.ini vergleichen"
en = "compare MAMP upload and POST limits in php.ini"
actions.append({"id": mode, "capability": "mamp." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "mamp-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["php.ini"] = "post_max_size=0"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.de.appsolute.mamp", "version": 1,
        "platform": "macos", "app": {"id": "de.appsolute.MAMP",
                                     "name": "MAMP"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["MAMP PHP php.ini"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
