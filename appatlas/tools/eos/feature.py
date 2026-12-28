#!/usr/bin/python3 -I
"""Report every hint variant of an exact feature from the installed ETC defaults."""
import csv
import sys
from pathlib import Path

APP = Path("/Applications/Eos Family Welcome Screen.app/Contents/MacOS/Eos Family.app")
TABLE = APP / "Contents/Resources/FixtureData/Feature_Defaults.txt"


def lookup(source):
    with source.open("rb") as f:
        data = f.read(513)
    term = data.decode("utf-8").strip().casefold()
    if not term or len(data) > 512 or not term.isprintable():
        raise ValueError
    with TABLE.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.reader(src):
            if len(row) != 6 or row[0].startswith("//") or row[0].strip().casefold() != term:
                continue
            name, hint, low, high, default, both = (v.strip() for v in row)
            yield (f"ETC default | {name} | hint {hint} | min {low} | max {high} | "
                   f"initial {default} | bidirectional {both}")


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "lookup":
            raise ValueError
        results = list(lookup(Path(source)))
        if not results:
            raise ValueError
        print("\n".join(results))
    except (ValueError, OSError, csv.Error):
        sys.exit("Expected an exact installed Eos feature name such as Pan or Color Temperature")
