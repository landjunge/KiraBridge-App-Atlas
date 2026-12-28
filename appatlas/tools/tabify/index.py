#!/usr/bin/python3 -I
"""Convert only leading indentation with fixed tab stops."""
import re
import sys
from pathlib import Path


def convert(data, mode):
    if not data or len(data) > 1024**2 or b"\0" in data:
        raise ValueError
    data.decode("utf-8")
    direction, width = mode.split("-")
    if direction not in ("tabs", "spaces") or width not in ("2", "4", "8"):
        raise ValueError
    width = int(width)

    def indent(match):
        size = len(match[0].expandtabs(width))
        if direction == "spaces":
            return b" " * size
        return b"\t" * (size // width) + b" " * (size % width)

    bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
    return bom + re.sub(rb"(?:\A|(?<=[\r\n]))[ \t]+", indent, data[len(bom):])


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        with Path(source).open("rb") as stream:
            sys.stdout.buffer.write(convert(stream.read(1024**2 + 1), mode))
    except (ValueError, OSError):
        sys.exit("Expected nonempty UTF-8 text up to 1 MiB and a supported indent mode")
