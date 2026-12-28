"""Isolated synthetic VPM projects. Never open Unity or modify package sources."""

import json
from pathlib import Path


def trial(n):
    editor = f"2022.3.{n}f1"
    package = f"org.example.unit{n}"
    version = f"1.{n}.0"
    files = {"Project/Packages/manifest.json": '{"dependencies":{}}',
             "Project/Packages/vpm-manifest.json": '{"dependencies":{},"locked":{}}',
             f"Project/Packages/{package}/package.json": json.dumps({"name": package,
                                                                     "version": version}),
             "Project/Assets/keep": "unchanged"}
    if n:
        files["Project/ProjectSettings/ProjectVersion.txt"] = f"m_EditorVersion: {editor}\n"
    report = {"unity_version": editor, "packages": [{"name": package, "installed": version,
                                                       "locked": None, "requested": []}]}
    target = "report.json"
    return {"files": files, "values": {"source": "Project", "target": target},
            "expect": [{"file": target, "is": "equals",
                        "text": json.dumps(report, separators=(",", ":")) + "\n"}] if n
            else [{"file": target, "is": "absent"}], "refused": not n}


folder = Path("cards/macos/alcom")
folder.mkdir(exist_ok=True)
title = "Unity-Version und installierte Projektpakete als JSON speichern"
action = {"id": "project.info", "capability": "alcom.project.info", "effect": "write",
          "on_existing": "fail", "title": title, "intents": {"de": [title],
          "en": ["save Unity version and installed project packages as JSON"]},
          "params": {"source": {"type": "input_file", "kind": "directory"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "vrc-get", "stdout": "{target}",
                      "args": ["info", "project", "--project", "{source}", "--json-format", "1"]}]}
card = {"format": "kb-appcard/2", "id": "macos.com.anatawa12.vrc-get-gui", "version": 1,
        "platform": "macos", "app": {"id": "com.anatawa12.vrc-get-gui", "name": "ALCOM"},
        "compat": {"builds": [{"version": "1.1.8", "build": "1.1.8"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["vrc-get 1.9.2 info project --help"]}}
plan = {"project.info": {"positive": [trial(n) for n in range(1, 6)], "negative": trial(0)}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
