"""Generate Keka-compatible XZ file actions."""
import base64
import json
import lzma
from pathlib import Path


def trial(n):
    value = ["Atlas", "Grüße\n", "a" * 8192, "one\ntwo", "😃"][n]
    data = lzma.compress(value.encode())
    return {"files": {"a.xz": {"base64": base64.b64encode(data).decode()}, "other": "keep"},
            "values": {"source": "a.xz", "target": "out"},
            "expect": [{"file": "out", "is": "equals", "text": value}]}


folder = Path("cards/macos/keka")
folder.mkdir(exist_ok=True)
base = folder.parent / "archive-utility"
card = json.loads((base / "card.json").read_text())
pack = next(a for a in card["actions"] if a["id"] == "lzma-compress")
unpack = json.loads(json.dumps(pack))
unpack["routes"] = [{"id": "cli", "kind": "cli", "tool": "keka-xz",
                     "stdout": "{target}", "args": ["unpack", "{source}"]}]
for action, mode, de, en in [
    (pack, "pack", "Keka Datei als XZ komprimieren", "compress a file to XZ for Keka"),
    (unpack, "unpack", "Keka einzelne XZ-Datei entpacken", "decompress a single Keka XZ file"),
]:
    action.update(id=mode, capability="keka."+mode, title=de, intents={"de": [de], "en": [en]})
card.update(id="macos.com.aone.keka", version=1, app={"id": "com.aone.keka", "name": "Keka"},
            actions=[pack, unpack], origin={"author": "KiraBridge App Atlas",
                                           "sources": ["Keka Info.plist XZ Archive", "compression_tool -h"]})
negative = trial(0)
negative["files"]["a.xz"] = "not xz"
negative.update(refused=True, expect=[{"file": "out", "is": "absent"}])
plan = {"pack": json.loads((base / "plan.json").read_text())["lzma-compress"],
        "unpack": {"positive": [trial(n) for n in range(5)], "negative": negative}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
