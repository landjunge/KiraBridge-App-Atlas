"""Check built-in KieselWesen graph export."""
import json
from pathlib import Path


def trial(n):
    nodes = [{"id": "Ä" + str(i)} for i in range(n + 1)]
    edges = [{"id": str(i), "nodeA": "Ä0", "nodeB": "Ä" + str(i), "strength": i} for i in range(1, n+1)]
    term = json.dumps({"nodes": nodes, "edges": edges, "log": {"events": [{"id": "hidden"}]}})
    text = json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False, indent=2) + "\n"
    return {"files": {"Run.json": term, "other": "keep"},
            "values": {"source": "Run.json", "target": "Graph.json"},
            "expect": [{"file": "Graph.json", "is": "equals", "text": text}]}


folder = Path("cards/macos/kiesel")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "export"
de = "KieselWesen Lauf als JSON-Graph exportieren"
en = "export a KieselWesen run as a JSON graph"
actions.append({"id": mode, "capability": "kiesel." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "kiesel-graph",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Run.json"] = json.dumps({"nodes": [{"id":"a"}]*2, "edges":[]})
negative.update(refused=True, expect=[{"file": "Graph.json", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.de.netzwerkpunkt.kieselwesen", "version": 1,
        "platform": "macos", "app": {"id": "de.netzwerkpunkt.kieselwesen",
                                     "name": "KieselWesen"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["KieselWesen graphExport.ts"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
