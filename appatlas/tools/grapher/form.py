#!/usr/bin/python3 -I
"""Find an exact 2D or 3D equation template without opening Grapher."""
import plistlib
import sys
from pathlib import Path

TABLE = Path("/System/Applications/Utilities/Grapher.app/Contents/Resources/DefinitionTemplates.plist")


def lookup(data, term):
    dim, name = term.strip().split(maxsplit=1)
    if dim.upper() not in ("2D", "3D"):
        raise ValueError
    expression, = [item["Expression"] for group in data[dim.upper()] for item in group["Content"]
                   if item["Description"].casefold() == name.casefold()]
    if not isinstance(expression, str) or not expression:
        raise ValueError
    return expression


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "lookup":
            raise ValueError
        with Path(sys.argv[2]).open("rb") as stream:
            raw = stream.read(257)
        if len(raw) > 256:
            raise ValueError
        print(lookup(plistlib.loads(TABLE.read_bytes()), raw.decode("utf-8")))
    except (ValueError, KeyError, TypeError, OSError, plistlib.InvalidFileException):
        sys.exit("expected an installed Grapher template, e.g. 2D Polar Curve")
