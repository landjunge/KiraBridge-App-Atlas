"""Cover five declared capacities and a contradictory extent."""
import base64
import json
import struct
from pathlib import Path


def trial(n):
    sectors = (n + 1) * 8192
    count = sectors if n != 5 else 1
    head = struct.pack("<4sIIQQQQ", b"KDMV", 1, 3, sectors, 128, 1, 1)
    body = f'createType="monolithicSparse"\nRW {count} SPARSE "test.vmdk"\n'.encode()
    data = head.ljust(512, bytes(1)) + body.ljust(512, bytes(1))
    return {"files": {"test.vmdk": {"base64": base64.b64encode(data).decode()}, "other": "keep"},
            "values": {"source": "test.vmdk", "target": "Report.txt"},
            "expect": [{"file": "Report.txt", "is": "equals", "text": f"{sectors*512} bytes\n"}]}


folder = Path("cards/macos/vmware")
folder.mkdir(exist_ok=True)
de = "Virtuelle Kapazität einer VMware Fusion VMDK in Bytes lesen"
action = {"id": "capacity", "capability": "vmware.capacity", "effect": "write",
          "on_existing": "fail", "title": de, "intents": {"de": [de],
          "en": ["read declared VMware Fusion VMDK capacity in bytes"]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "vmware-index",
                      "stdout": "{target}", "args": ["inspect", "{source}"]}]}
card = {"format": "kb-appcard/2", "id": "macos.com.vmware.fusion", "version": 1,
        "platform": "macos", "app": {"id": "com.vmware.fusion", "name": "VMware Fusion"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["VMware Fusion vmware-vdiskmanager type 0 images"]}}
negative = trial(5)
negative.update(refused=True, expect=[{"file": "Report.txt", "is": "absent"}])
plan = {"capacity": {"positive": [trial(n) for n in range(5)], "negative": negative}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
