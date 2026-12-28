#!/usr/bin/python3 -I
"""Look up a scaled parameter by exact identifier without starting audio."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

TABLE = Path("/Applications/Waves/Plug-Ins V15/CR8 Sampler.bundle/Contents/PlugIns/1397969478.bundle/Contents/Resources/ParamXML/1000.xml")


def lookup(source):
    with source.open("rb") as f:
        data = f.read(257)
    key = data.decode("ascii").strip()
    if len(data) > 256 or not re.fullmatch("PARAM_[A-Za-z0-9_]{1,120}", key):
        raise ValueError
    if TABLE.is_symlink() or TABLE.stat().st_size > 4194304:
        raise ValueError
    row, = [r for r in ET.parse(TABLE).getroot().findall("Parameter") if r.get("Name") == key]
    fields = [row.findtext("Scale/" + k) for k in ("Minimum", "Maximum", "Resolution", "ScaleType")]
    if not all(fields):
        raise ValueError
    return " | ".join([key, row.findtext("Label", "").strip(), *fields])


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "lookup":
            raise ValueError
        print(lookup(Path(source)))
    except (ValueError, OSError, ET.ParseError):
        sys.exit("Expected a single installed CR8 Sampler parameter ID with a scale, e.g. PARAM_OUT_GAIN")
