#!/usr/bin/python3 -I
"""Count declared frames in either packaged catalog without loading artwork."""
import json
import sys
from pathlib import Path

BASE = Path("/Applications/VideoEraser.app/Contents/Resources")


def lookup(term):
    catalog, _, name = term.strip().partition(":")
    if catalog not in ("effect", "motion") or not name.strip():
        raise ValueError
    path = BASE / (catalog.title() + "Data.json")
    if path.is_symlink() or path.stat().st_size > 4194304:
        raise ValueError
    # The shipped motion data includes unescaped control characters in strings.
    data = json.loads(path.read_text(encoding="utf-8"), strict=catalog != "motion")
    if not isinstance(data, dict):
        raise ValueError
    name = name.strip()
    keys = [k for k in data if k.strip() == name]
    if not keys:
        keys = [k for k in data if k.strip().casefold() == name.casefold()]
    key, = keys
    frames = data[key]
    if not isinstance(frames, list) or not all(isinstance(item, dict) for item in frames):
        raise ValueError
    return f"{catalog} | {key.strip()} | {len(frames)}"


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
        sys.exit("Use effect:Transition or motion:Transition and spell ambiguous names exactly")
