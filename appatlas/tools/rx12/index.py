#!/usr/bin/python3 -I
"""Inspect RX XML presets or JSON module chains without running effects."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(8388609)
    if len(raw) > 8388608 or b"\0" in raw:
        raise ValueError
    text = raw.decode("utf-8-sig").strip()
    if text.startswith("{"):
        actions = json.loads(text)["actions"]
        rows = actions["Value"]
        if actions["Type"] != "Array" or not isinstance(rows, list) or not rows:
            raise ValueError
        if not all(row["Type"] == "Base64" and isinstance(row["Value"], str) and row["Value"] for row in rows):
            raise ValueError
        return f"Module Chain: {len(rows)} actions"
    if "<!" in text:
        raise ValueError
    root = ET.fromstring(text)
    version = root.attrib["PresetVer"]
    if not version.isdecimal() or len(version) > 8 or not root.tag.isidentifier():
        raise ValueError
    return f"{root.tag} v{version}: {len(root.findall('.//Param'))} Param"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, KeyError, TypeError, RecursionError, ET.ParseError, OSError):
        sys.exit("expected a UTF-8 RX preset or module chain up to 8 MiB")
