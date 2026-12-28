#!/usr/bin/python3 -I
"""Look up a scaled parameter by exact identifier without starting audio."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path("/Applications/Waves/Plug-Ins V15")
MODELS = {"grand80": "Electric Grand 80", "electric200": "Electric200", "electric88": "Electric88",
          "clavinet": "Clavinet", "fingers": "Bass Fingers", "slapper": "Bass Slapper",
          "flow": "Flow Motion", "ovox": "OVox", "studioverse": "StudioVerse Instruments"}


def lookup(mode, source):
    table = BASE / (MODELS[mode] + ".bundle") / "Contents/Resources/ParamXML/1000.xml"
    with source.open("rb") as f:
        data = f.read(257)
    key = data.decode("ascii").strip()
    if len(data) > 256 or not re.fullmatch("PARAM_[A-Za-z0-9_]{1,120}", key):
        raise ValueError
    if table.is_symlink() or table.stat().st_size > 4194304:
        raise ValueError
    row, = [r for r in ET.parse(table).getroot().findall("Parameter") if r.get("Name") == key]
    fields = [row.findtext("Scale/" + k) for k in ("Minimum", "Maximum", "Resolution", "ScaleType")]
    if not all(fields):
        raise ValueError
    return " | ".join([key, row.findtext("Label", "").strip(), *fields])


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        print(lookup(mode, Path(source)))
    except (KeyError, ValueError, OSError, ET.ParseError):
        sys.exit("Expected a single installed Waves V15 parameter ID with a scale")
