#!/usr/bin/python3 -I
"""Read movie header durations from a fixed set of bundled MP4 lessons."""
import struct
import sys
from pathlib import Path

BASE = Path("/Applications/HTML5 and CSS QuickLook Guide.app/Contents/Resources/Data/StreamingAssets/HTML & CSS 100")


def box(stream, end, wanted):
    while stream.tell() + 8 <= end:
        start = stream.tell()
        size, kind = struct.unpack(">I4s", stream.read(8))
        if size == 1:
            size, = struct.unpack(">Q", stream.read(8))
        if start + size < stream.tell() or start + size > end:
            raise ValueError
        if kind == wanted:
            return start + size
        stream.seek(start + size)
    raise ValueError


def duration(index):
    path = BASE / f"HTML & CSS 100_{index}.mp4"
    if path.is_symlink() or not path.is_file():
        raise ValueError
    with path.open("rb") as stream:
        end = box(stream, path.stat().st_size, b"moov")
        limit = box(stream, end, b"mvhd")
        version = stream.read(1)
        if version not in (b"\x00", b"\x01"):
            raise ValueError
        wide = version == b"\x01"
        stream.seek(19 if wide else 11, 1)
        rate, ticks = struct.unpack(">IQ" if wide else ">II", stream.read(12 if wide else 8))
        if stream.tell() > limit or not rate or not ticks:
            raise ValueError
        return round(ticks * 1000 / rate)


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "duration":
        raise ValueError
    with Path(sys.argv[2]).open("rb") as stream:
        raw = stream.read(33)
    key = raw.strip().decode("ascii")
    if len(raw) > 32 or key not in ["all", *map(str, range(1, 21))]:
        raise ValueError
    indices = range(1, 21) if key == "all" else [int(key)]
    rows = [(i, duration(i)) for i in indices]
    for i, ms in rows:
        print(f"Lesson {i}: {ms} ms")
    if key == "all":
        print(f"Total: {sum(ms for _, ms in rows)} ms")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, struct.error):
        sys.exit("expected lesson number 1 to 20 or all and installed HTML5 and CSS QuickLook Guide")
