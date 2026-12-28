#!/usr/bin/python3 -I
"""Look up a scaled parameter by exact identifier without starting audio."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path("/Applications/Waves/Plug-Ins V15/StudioVerse Instruments.bundle/Contents")
MODELS = ["Main", "MIDI", "Parallel", "Xover"]


def table_path(model):
    if model not in MODELS:
        raise ValueError
    base = BASE if model == "Main" else BASE / "PlugIns" / (model + " Split.bundle/Contents")
    return base / "Resources/ParamXML/1000.xml"


def lookup(source):
    with source.open("rb") as f:
        data = f.read(257)
    model, key = data.decode("ascii").strip().split()
    table = table_path(model)
    if len(data) > 256 or not re.fullmatch("PARAM_[A-Za-z0-9_]{1,120}", key):
        raise ValueError
    if table.is_symlink() or table.stat().st_size > 4194304:
        raise ValueError
    row, = [r for r in ET.parse(table).getroot().findall("Parameter") if r.get("Name") == key]
    if row.find("Scale") is None:
        return f"{model} {key} | No scale"
    omit = row.findtext("Scale/OmitFromMap")
    if omit is not None and omit.isdecimal():
        return f"{model} {key} | OmitFromMap {omit}"
    fields = [row.findtext("Scale/" + k) for k in ("Minimum", "Maximum", "Resolution", "ScaleType")]
    kind = row.find("Scale/ScaleType")
    if kind is not None and kind.get("Type") == "linearRanges":
        state = kind.findtext("State", "").strip()
        real = kind.findtext("RealWorld", "").strip()
        if not state or len(state.split()) != len(real.split()):
            raise ValueError
        fields[-1] = f"linearRanges {state} -> {real}"
    if not all(f and f.strip() for f in fields):
        raise ValueError
    return " | ".join([model + " " + key, row.findtext("Label", "").strip(), *map(str.strip, fields)])


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "lookup":
            raise ValueError
        print(lookup(Path(source)))
    except (ValueError, OSError, ET.ParseError):
        sys.exit("Expected a single installed StudioVerse Instruments parameter ID, e.g. Main PARAM_INPUT")
