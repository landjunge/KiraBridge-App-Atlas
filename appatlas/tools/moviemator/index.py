#!/usr/bin/python3 -I
"""Inspect MLT structures without resolving media or loading plugins."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(8388609)
    if len(raw) > 8388608 or b"\0" in raw or source.suffix.lower() not in {".mlt", ".mmp"}:
        raise ValueError
    text = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError
    root = ET.fromstring(text)
    if root.tag not in {"mlt", "producer"}:
        raise ValueError
    ids = set()
    links = []
    counts = dict.fromkeys(("producer", "playlist", "track", "entry", "filter", "transition"), 0)
    if root.get("parent"):
        links.append(root.get("parent"))
    for item in root.iter():
        if item.tag in counts:
            counts[item.tag] += 1
        if item.tag in {"producer", "playlist", "tractor", "chain", "multitrack"}:
            name = item.get("id")
            if name:
                if name in ids:
                    raise ValueError
                ids.add(name)
        if item.tag in {"track", "entry"}:
            links.append(item.get("producer"))
    report = " ".join(f"{key}={value}" for key, value in counts.items())
    return f"{root.tag} {report} missing={sum(link not in ids for link in links)}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, ET.ParseError, OSError):
        sys.exit("expected UTF-8 MovieMator MMP/MLT up to 8 MiB with unique source IDs")
