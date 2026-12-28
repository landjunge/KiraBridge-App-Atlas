"""Generate offline export cases including fractional half-extents and boundary values."""
import json
from pathlib import Path

folder = Path("cards/macos/blender")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
for mode, names, de, en in [
    ("box", ["width", "depth", "height"], "Quader als OBJ erstellen", "create an OBJ box"),
    ("cylinder", ["radius", "height"], "Zylinder als OBJ erstellen", "create an OBJ cylinder"),
]:
    params = {name: {"type": "integer", "min": 1, "max": 1000} for name in names}
    params["target"] = {"type": "output_file", "kind": "file"}
    actions.append({"id": mode, "capability": "blender." + mode, "effect": "write",
                    "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                    "params": params, "routes": [{"id": "cli", "kind": "cli", "tool": "blender-solid",
                    "stdout": "{target}", "args": [mode] + ["{" + k + "}" for k in names]}]})
    cases = []
    for i, size in enumerate([1, 2, 9, 45, 1000]):
        dims = [size, i+3, i+7][:len(names)]
        cases.append({"files": {"control": "keep"}, "values": dict(zip(names, dims), target="Solid.obj"),
                      "expect": [{"file": "Solid.obj", "is": "closed_obj", "dims": dims}]})
    negative = {"files": {"Solid.obj": "keep"}, "values": cases[0]["values"],
                "expect": [{"file": "Solid.obj", "is": "equals", "text": "keep"}], "refused": True}
    plan[mode] = {"positive": cases, "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.org.blenderfoundation.blender", "version": 1,
        "platform": "macos", "app": {"id": "org.blenderfoundation.blender", "name": "Blender"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Blender CLI help and bpy.ops.wm.obj_export"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
