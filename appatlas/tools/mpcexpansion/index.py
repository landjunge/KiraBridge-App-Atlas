#!/usr/bin/python3 -I
"""Check MPC expansion metadata without following image or content paths."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(262145)
    if len(raw) > 262144 or b"\0" in raw or source.suffix.lower() != ".xml":
        raise ValueError
    text = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError
    root = ET.fromstring(text)
    if root.tag != "expansion" or root.get("version") != "1.0":
        raise ValueError
    fields = {}
    for key in ("identifier", "title", "manufacturer", "version", "type", "img", "directory", "separator"):
        nodes = root.findall(key)
        if len(nodes) != 1 or len(nodes[0]) or not (nodes[0].text or "").strip():
            raise ValueError
        fields[key] = nodes[0].text.strip()
    name = fields["identifier"]
    version = fields["version"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)+", name) or len(name) > 200:
        raise ValueError
    if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6}){1,3}", version):
        raise ValueError
    image = fields["img"] in {name + ext for ext in (".jpg", ".jpeg", ".png")}
    directory = fields["directory"] == name
    return f"{name} v{version} image_match={image} directory_match={directory}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, ET.ParseError, OSError):
        sys.exit("expected UTF-8 MPC expansion XML 1.0 with eight fields up to 256 KiB")
