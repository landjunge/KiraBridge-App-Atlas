#!/usr/bin/python3 -I
"""Report seven XMP field flags without returning metadata values."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(8388609)
    if len(raw) > 8388608 or b"\0" in raw or source.suffix.lower() != ".xmp":
        raise ValueError
    text = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError
    root = ET.fromstring(text)
    rdf = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}RDF"
    if root.tag != rdf and (root.tag != "{adobe:ns:meta/}xmpmeta" or len(root.findall(rdf)) != 1):
        raise ValueError
    node = root if root.tag == rdf else root.find(rdf)
    names = {name for item in node.iter() for name in (item.tag, *item.attrib)}
    dc = "{http://purl.org/dc/elements/1.1/}"
    exif = "{http://ns.adobe.com/exif/1.0/}"
    fields = {
        "creator": dc + "creator",
        "keywords": dc + "subject",
        "rating": "{http://ns.adobe.com/xap/1.0/}Rating",
        "date": exif + "DateTimeOriginal",
        "latitude": exif + "GPSLatitude",
        "longitude": exif + "GPSLongitude",
        "regions": "{http://www.metadataworkinggroup.com/schemas/regions/}RegionList",
    }
    return " ".join(f"{key}={int(name in names)}" for key, name in fields.items())


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, ET.ParseError, OSError):
        sys.exit("expected UTF-8 XMP with RDF up to 8 MiB")
