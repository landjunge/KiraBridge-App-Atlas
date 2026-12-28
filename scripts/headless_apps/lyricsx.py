"""Check timestamp order in synthetic files."""
import json
from pathlib import Path


def trial(n):
    term = "[ar:QA]\n[00:02.5][00:02.500]A\n" + f"[00:0{n}.00]B"
    text = f"timestamps=3 duplicates=1 backwards={int(n < 3)}\n"
    return {"files": {"Example.lrcx": term, "other": "keep"},
            "values": {"source": "Example.lrcx", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/lyricsx")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "LyricsX Zeitmarken in LRC oder LRCX prüfen"
en = "inspect LyricsX timestamps in LRC or LRCX"
actions.append({"id": mode, "capability": "lyricsx." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "lyricsx-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Example.lrcx"] = "[00:61]B"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.ddddxxx.lyricsx", "version": 1,
        "platform": "macos", "app": {"id": "ddddxxx.LyricsX",
                                     "name": "LyricsX"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["LyricsX Info.plist org.lyricsx.lrcx"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
