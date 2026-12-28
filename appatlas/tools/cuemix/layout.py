#!/usr/bin/python3 -I
"""Find an exact dependency in the installed iPad layout without sending OSC."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LAYOUT = Path("/Applications/CueMix FX.app/Contents/Resources/TouchOSC-iPad.layout_description")


def lookup(source):
    with source.open("rb") as f:
        data = f.read(257)
    if len(data) > 256:
        raise ValueError
    page, key = data.decode("ascii").split()
    pages = ET.parse(LAYOUT).findall("./XSET/XSET[@type='PAGE']")
    section, = [p for p in pages if p.get("name") == page]
    options = section.findall("./XSET[@type='DEPENDENCIES']/TEXT")
    field, = [x for x in options if x.get("name") == key]
    if not field.get("type") or not field.text:
        raise ValueError
    return f"{page} {key} | {field.get('type')} | {field.text.strip()}"


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "lookup":
            raise ValueError
        print(lookup(Path(source)))
    except (ValueError, OSError, ET.ParseError):
        sys.exit("Expected an exact CueMix FX page and field, e.g. /reverb time")
