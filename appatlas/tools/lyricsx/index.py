#!/usr/bin/python3 -I
"""Summarize leading LRC timestamps without returning text or metadata."""
import re
import sys
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(2097153)
    if len(raw) > 2097152 or b"\0" in raw or source.suffix.lower() not in {".lrc", ".lrcx"}:
        raise ValueError
    seen = set()
    count = backwards = 0
    last = -1
    stamp = re.compile(r"\[([0-9]{1,5}):([0-5][0-9])(?:\.([0-9]{1,3}))?\]")
    for row in raw.decode("utf-8-sig").splitlines():
        row = row.strip()
        if not row or re.fullmatch(r"\[[a-zA-Z][\w-]*:.*\]", row):
            continue
        pos = 0
        while match := stamp.match(row, pos):
            mins, secs, frac = match.groups()
            value = (int(mins) * 60 + int(secs)) * 1000 + int((frac or "").ljust(3, "0"))
            backwards += value < last
            seen.add(value)
            last = value
            count += 1
            pos = match.end()
        if not pos or re.match(r"\[\d", row[pos:]):
            raise ValueError
    if not count:
        raise ValueError
    return f"timestamps={count} duplicates={count-len(seen)} backwards={backwards}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError):
        sys.exit("expected timestamped UTF-8 LRC/LRCX up to 2 MiB")
