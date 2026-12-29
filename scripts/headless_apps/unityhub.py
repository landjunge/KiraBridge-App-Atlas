"""Generate exact editor matches for local Unity Hub installations."""
import json
from pathlib import Path


def trial(n):
    version = ("2022.3.22f1", "6000.6.0f1")[n % 2]
    text = "m_EditorVersion: " + version
    if n > 1:
        text += "\nm_EditorVersionWithRevision: " + version + " (abcdef123456)"
    if n == 4:
        text = "\ufeff" + text.replace("\n", "\r\n")
    return {"files": {"ProjectVersion.txt": text, "other": "keep"},
            "values": {"source": "ProjectVersion.txt", "target": "Report.txt"},
            "expect": [{"file": "Report.txt", "is": "equals", "text": "Verified Unity Editor " + version + "\n"}]}


dest = Path("cards/macos/unityhub")
dest.mkdir(exist_ok=True)
bad = trial(0)
bad["files"]["ProjectVersion.txt"] = "m_EditorVersion: 6000.0.987f1"
bad.update(refused=True, expect=[{"file": "Report.txt", "is": "absent"}])
plan = {"verify-editor": {"positive": [trial(n) for n in range(5)], "negative": bad}}
de = "Installierten Unity Editor für ProjectVersion.txt prüfen"
en = "verify the installed Unity editor for ProjectVersion.txt"
action = {"id": "verify-editor", "capability": "unityhub.verify-editor", "effect": "write",
          "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "unityhub-index",
                      "args": ["inspect", "{source}"], "stdout": "{target}"}]}
card = {"format": "kb-appcard/2", "id": "macos.com.unity3d.unityhub", "version": 1,
        "platform": "macos", "app": {"id": "com.unity3d.unityhub", "name": "Unity Hub"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Unity Hub CLI editors verify and ProjectVersion.txt"]}}
for key, data in (("card", card), ("plan", plan)):
    (dest / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
