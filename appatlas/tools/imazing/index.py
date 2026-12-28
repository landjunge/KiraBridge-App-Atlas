#!/usr/bin/python3 -I
"""Read the shipped profile schema without touching user profiles or devices."""
import plistlib
import re
import sys
from pathlib import Path

BASE = Path("/Applications/iMazing.app/Contents/MacOS/iMazing Profile Editor.app/Contents/Resources/Manifests")


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(257)
    key = raw.decode("ascii").strip()
    if len(raw) > 256 or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", key):
        raise ValueError
    path = BASE / (key + ".plist")
    if path.resolve(strict=True) != path or path.name not in {f.name for f in BASE.iterdir()}:
        raise ValueError
    with path.open("rb") as stream:
        data = stream.read(524289)
    if len(data) > 524288:
        raise ValueError
    item = plistlib.loads(data)
    return "{} | {} | {}".format(item["pfm_title"], item["pfm_domain"], len(item["pfm_subkeys"]))


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, KeyError, TypeError, OSError, plistlib.InvalidFileException):
        sys.exit("expected the exact name of an installed iMazing manifest without .plist")
