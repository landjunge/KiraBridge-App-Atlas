#!/usr/bin/python3 -I
"""Read the duration of named bundled video clips without playback."""
import struct
import sys
from pathlib import Path

BASE = Path("/Applications/IntroMate.app/Contents/Resources/Footage/Movies")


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
    path = BASE / f"{index}.mov"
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

def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(65)
    key = raw.strip().decode("ascii")
    if len(raw) > 64 or BASE.resolve(strict=True) != BASE:
        raise ValueError
    names = sorted(f.stem for f in BASE.glob("*.mov") if f.is_file() and not f.is_symlink())
    if not names or key not in ["all", *names]:
        raise ValueError
    rows = names if key == "all" else [key]
    return "\n".join(f"{name}: {duration(name)} ms" for name in rows)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError, struct.error):
        sys.exit("expected exact IntroMate clip name without .mov or all")
