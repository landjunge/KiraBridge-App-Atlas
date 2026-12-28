#!/usr/bin/python3 -I
"""Count archive members without reading notes."""
import sys
import zipfile
from pathlib import Path


def inspect_index(source):
    if source.suffix.lower() != ".note" or source.stat().st_size > 32 * 1024**2:
        raise ValueError
    with zipfile.ZipFile(source) as archive:
        names = archive.namelist()
    roots, files = set(), set()
    for name in names:
        parts = name.rstrip("/").split("/")
        if any(x in ("", ".", "..") or "\\" in x for x in parts):
            raise ValueError
        roots.add(parts[0])
        if not name.endswith("/"):
            files.add("/".join(parts[1:]))
    if len(roots) != 1 or len(names) != len(set(names)) or "" in files:
        raise ValueError
    if not {"Session.plist", "metadata.plist"} <= files:
        raise ValueError
    pdfs = sum(x.startswith("PDFs/") and x.lower().endswith(".pdf") for x in files)
    images = sum(x.startswith("Images/") for x in files)
    return f"files={len(files)} pdf={pdfs} images={images}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError, zipfile.BadZipFile, NotImplementedError):
        sys.exit("expected a single Notability .note archive up to 32 MiB")
