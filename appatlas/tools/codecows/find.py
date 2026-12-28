#!/usr/bin/python3 -I
"""Literal search of the local CodeCows catalog without changing the clipboard."""
import sys
from pathlib import Path

CATALOG = Path("/Applications/CodeCows.app/Contents/Resources/cows.txt")


def matches(source):
    with source.open("rb") as f:
        query = f.read(513)
    if len(query) > 512:
        raise ValueError
    term = query.decode("utf-8").strip().casefold()
    if not 2 <= len(term) <= 120 or not term.isprintable():
        raise ValueError
    if CATALOG.is_symlink() or CATALOG.stat().st_size > 1024**2:
        raise ValueError
    lines = CATALOG.read_text(encoding="utf-8").splitlines()
    return [f"{i}: {line.strip()}" for i, line in enumerate(lines, 1) if term in line.casefold()]


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "find":
            raise ValueError
        results = matches(Path(source))
        print("\n".join(results) if results else "No matches")
    except (ValueError, OSError):
        sys.exit("Expected the CodeCows catalog and one UTF-8 search line of 2 to 120 characters")
