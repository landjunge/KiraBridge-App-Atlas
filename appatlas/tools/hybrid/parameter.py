#!/usr/bin/python3 -I
"""Look up a VST parameter by number or unambiguous exact name."""
import sys
from pathlib import Path

TABLE = Path("/Library/Audio/Plug-Ins/Components/Hybrid.component/Contents/Resources/SYParameters.txt")


def lookup(term):
    if TABLE.is_symlink() or TABLE.stat().st_size > 1048576:
        raise ValueError
    lines = TABLE.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].split("\t") != ["vst param #", "name", "min", "max", "display", "unit", "default"]:
        raise ValueError
    key = term.strip().casefold()
    rows = [line.split("\t") for line in lines[1:]]
    if not key or any(len(row) != 7 for row in rows):
        raise ValueError
    row, = [r for r in rows if (r[0] if key.isdecimal() else r[1].strip().casefold()) == key]
    return f"{row[0]} | {row[1].strip()} | min {row[2]} | max {row[3]} | unit {row[5]} | default {row[6]}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "lookup":
            raise ValueError
        with Path(sys.argv[2]).open("rb") as stream:
            raw = stream.read(257)
        if len(raw) > 256:
            raise ValueError
        print(lookup(raw.decode("utf-8")))
    except (ValueError, OSError):
        sys.exit("expected a unique Hybrid VST parameter number or exact name, e.g. 300")
