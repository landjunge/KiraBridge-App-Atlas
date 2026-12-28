"""Check MPC Beats MIDI Learn mappings."""
import json
from pathlib import Path


def trial(n):
    term = '<MidiLearnMap_><midiPreamble><message base64:payload=""/></midiPreamble>'
    for i in range(n+1):
        term += f'<pairing><Target_ Target_control="{i}"/><Mapping_ Mapping_channel="1" '
        term += f'Mapping_type="1" Mapping_control="4" Mapping_data1="{i}" Mapping_reverse="{i%2}"/></pairing>'
    term += '</MidiLearnMap_>'
    text = f"pairs={n+1} targets={n+1} channel_values=1 reversed={(n+1)//2}\n"
    return {"files": {"Map.xmm": term, "other": "keep"},
            "values": {"source": "Map.xmm", "target": "Found.txt"},
            "expect": [{"file": "Found.txt", "is": "equals", "text": text}]}


folder = Path("cards/macos/mpcbeats")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "inspect"
de = "MPC Beats MIDI Learn Zuordnungen in XMM prüfen"
en = "inspect MPC Beats MIDI Learn assignments in XMM"
actions.append({"id": mode, "capability": "mpcbeats." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "mpcbeats-index",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Map.xmm"] = "<MidiLearnMap_><pairing/></MidiLearnMap_>"
negative.update(refused=True, expect=[{"file": "Found.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.akaipro.mpc", "version": 1,
        "platform": "macos", "app": {"id": "com.akaipro.mpc",
                                     "name": "MPC Beats"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["MPC Beats Midi Learn XMM"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
