"""Generate parameter lookups using fixed reference values from each installed V15 table."""
import json
import plistlib
import sys
from pathlib import Path

MODELS = {
    "flow-motion": ("flow", "Flow Motion", "flow-motion"),
    "electric88": ("electric88", "Electric88", "electric88"),
    "electric200": ("electric200", "Electric200", "electric200"),
    "electric-grand": ("grand80", "Electric Grand 80", "electric-grand-80"),
}
slug = sys.argv[1]
mode, name, suffix = MODELS[slug]
app = Path("/Applications/Waves/Applications V15") / (name + ".app")
bundle = plistlib.loads((app / "Contents/Info.plist").read_bytes())["CFBundleIdentifier"]
folder = Path("cards/macos") / slug
folder.mkdir(exist_ok=True)
original = Path("cards/macos/cr8/card.json")
card = json.loads(original.read_text())
card["app"] = {"id": bundle, "name": name}
card["id"] = "macos.com.wavesaudio." + suffix
card["origin"]["sources"] = [f"Waves {name} V15 ParamXML"]
card["compat"]["builds"] = [{"version": "0", "build": "0"}]
action, = card["actions"]
action["title"] = f"Wertebereich für {name} nachschlagen"
action["intents"] = {"de": [action["title"]], "en": [f"look up a {name} parameter range"]}
action["capability"] = "waves.lookup"
route, = action["routes"]
route.update(tool="waves-scale", args=[mode, "{source}"])


def trial(key, result):
    return {"files": {"ID.txt": key, "other": "keep"},
            "values": {"source": "ID.txt", "target": "Report.txt"},
            "expect": [{"file": "Report.txt", "is": "equals", "text": f"{key} | {result}\n"}]}


tests = [
    ("PARAM_NEXT_PRESET", "Next | 0 | 1 | 2 | toggle"),
    ("PARAM_PREVIOUS_PRESET", "Previous | 0 | 1 | 2 | toggle"),
    ("PARAM_TEMPO", "Tempo | 1 | 300 | 0.1 | linear"),
    ("PARAM_TEMPO_SOURCE", "Tempo Source | 0 | 1 | 2 | toggle"),
    ("PARAM_VU_LEFT", "VU Left | -48.0 | 0.0 | 0.1 | linear"),
]
if mode == "electric200":
    tests[-1] = ("PARAM_REFRESH_GUI", "dummy | 0 | 1 | 1 | toggle")
if mode == "electric88":
    tests[-1] = ("PARAM_DUMMY", "dummy | 0 | 1 | 1 | toggle")
if mode == "flow":
    tests[-1] = ("PARAM_VU_LEFT", "VU Left | -48.0 | 0.0 | 0.1 | linear")
negative = trial("PARAM_TEMPO_UNKNOWN", "")
negative.update(refused=True, expect=[{"file": "Report.txt", "is": "absent"}])
plan = {action["id"]: {"positive": [trial(*v) for v in tests], "negative": negative}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
