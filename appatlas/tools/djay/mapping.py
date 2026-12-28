#!/usr/bin/python3 -I
"""Report the number of mapping entries, never connected devices or personal profiles."""
import plistlib
import sys
from pathlib import Path

FOLDER = Path("/Applications/djay Pro.app/Contents/Resources/MIDI Mappings")


def search(source):
    with source.open("rb") as f:
        data = f.read(513)
    term = data.decode("utf-8").strip().casefold()
    if not 2 <= len(term) <= 120 or len(data) > 512 or not term.isprintable():
        raise ValueError
    profiles = sorted(FOLDER.glob("*.djayMidiMapping"))
    if not profiles:
        raise ValueError
    for p in profiles:
        if term not in p.stem.casefold():
            continue
        if p.is_symlink() or p.stat().st_size > 8388608:
            raise ValueError
        meta = plistlib.loads(p.read_bytes())
        yield f"{p.stem} | controls {len(meta.get('controls', []))} | outputs {len(meta.get('outputs', []))}"


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "search":
            raise ValueError
        print("\n".join(search(Path(source))) or "No matches")
    except (ValueError, TypeError, OSError, plistlib.InvalidFileException):
        sys.exit("Expected djay profiles and one UTF-8 search term of 2 to 120 characters")
