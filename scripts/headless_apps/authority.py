"""Generate self-contained Agent Authority observations. No live store involved."""

import json
from pathlib import Path

FORMATS = ["json", "text", "html"]
TOOLS = ["kirabridge", "threaddesk", "blockdesigner", "4allpass", "tollgate", "gnom-hub-v1"]


def trial(kind, n):
    fmt = FORMATS[n % 3]
    target = "Output/report." + fmt
    event = f"event-{n}"
    source = f"source-{n}"
    values = dict(source="Input", target=target, source_id=source, format=fmt)
    row = dict(source_id=source, ordinal=1)
    if kind == "report":
        name = f"Input/{event}.json"
        row.update(schema_version="agent-authority-observation-v1", id=event, kind="result",
                   reported_actor_type="fixture", task_key="hidden-key", content="hidden-message",
                   metadata={"source_authenticated": True})
    else:
        name = "Input/segment-1.jsonl"
        values.update(producer=TOOLS[n])
        row.update(schema_version="agent-authority-workflow-event-v1", source_tool=TOOLS[n],
                   event_id=event, event_type="task.accepted", timestamp="2026-10-18T12:00:00Z",
                   project_id="project-1", workflow_id="workflow-1", task_id="test:task",
                   original_task_id="test:task", bridge_task_id="kb-task-1", run_id="run-1",
                   handoff_id="handoff-1", handoff_revision=1, source_revision=7)
    return {"files": {name: json.dumps(row) + "\n", "Output/keep": "control"}, "values": values,
            "expect": [{"file": target, "is": "contains", "text": event}]}


folder = Path("cards/macos/authority")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for kind, de, en in [
    ("report", "Lokale JSON-Beobachtungen auswerten", "report on local JSON observations"),
    ("workflow", "Lokale Workflow-Ereignisse auswerten", "report on local workflow events"),
]:
    params = {"source": {"type": "input_file", "kind": "directory"},
              "target": {"type": "output_file", "kind": "file"},
              "source_id": {"type": "text"}, "format": {"type": "choice", "choices": FORMATS}}
    args = [kind, "{source}", "{source_id}"]
    if kind == "workflow":
        params["producer"] = {"type": "choice", "choices": TOOLS}
        args.append("{producer}")
    actions.append({"id": kind, "capability": "authority." + kind, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": params, "routes": [{"id": "cli", "kind": "cli",
                    "tool": "atlas-authority", "stdout": "{target}", "args": args + ["{format}"]}]})
    negative = trial(kind, 0)
    negative["values"]["source_id"] = "wrong-id"
    negative.update(refused=True, expect=[{"file": negative["values"]["target"], "is": "absent"}])
    plan[kind] = {"positive": [trial(kind, n) for n in range(6)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.de.agentauthority.observer", "version": 1,
        "platform": "macos", "app": {"id": "de.agentauthority.observer", "name": "Agent Authority"},
        "compat": {"builds": [{"version": "0.1.0", "build": "5"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Agent Authority CLI --help"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
