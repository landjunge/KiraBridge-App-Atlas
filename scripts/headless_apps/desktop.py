"""Exercise the bundled Git with isolated text patches."""
import json
from pathlib import Path


def trial(n):
    term, rows = "", []
    for i in range(1 + n % 2):
        name = ["test", "Grüße", "two words", "a-b", "v2"][n] + str(i) + ".txt"
        count = n + 1
        term += f"diff --git a/{name} b/{name}\n--- a/{name}\n+++ b/{name}\n"
        term += f"@@ -1 +1,{count} @@\n-old\n" + "+new\n" * count
        rows.append({"file": name, "added": count, "removed": 1})
    text = json.dumps(rows, ensure_ascii=False) + "\n"
    return {"files": {"Input.patch": term, "other": "keep"},
            "values": {"source": "Input.patch", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/desktop")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "stats"
de = "GitHub Desktop Patchstatistik je Datei als JSON speichern"
en = "save GitHub Desktop patch statistics per file as JSON"
actions.append({"id": mode, "capability": "desktop." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "desktop-patch",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Input.patch"] = "diff --git malformed"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.github.githubclient", "version": 1,
        "platform": "macos", "app": {"id": "com.github.GitHubClient",
                                     "name": "GitHub Desktop"},
        "compat": {"builds": [{"version": "2.2.1", "build": "28906"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["GitHub Desktop bundled git apply --numstat"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
