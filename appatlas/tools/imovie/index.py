#!/usr/bin/python3 -I
"""Read the scene settings of a Motion template without loading linked assets."""
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(2097153)
    if len(raw) > 2097152 or b"\0" in raw:
        raise ValueError
    text = raw.decode("utf-8-sig")
    if "<!ENTITY" in text or "<!DOCTYPE" in text.replace("<!DOCTYPE ozxmlscene>", ""):
        raise ValueError
    root = ET.fromstring(text)
    settings = root.findall("./scene/sceneSettings")
    if root.tag != "ozml" or len(settings) != 1:
        raise ValueError
    result = {}
    for key in ("width", "height", "duration", "frameRate", "NTSC"):
        nodes = settings[0].findall(key)
        if len(nodes) != 1 or len(nodes[0]) or not re.fullmatch("[0-9]{1,9}", nodes[0].text or ""):
            raise ValueError
        value = int(nodes[0].text)
        if (value > 1 if key == "NTSC" else value == 0):
            raise ValueError
        result[key] = value
    return result


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(json.dumps(inspect_index(Path(sys.argv[2]))))
    except (ValueError, ET.ParseError, OSError):
        sys.exit("expected one UTF-8 Motion scene with size, frame count, frame rate and NTSC flag")
