#!/usr/bin/python3 -I
"""Count archive members without reading project contents."""
import sys
import zipfile
from pathlib import Path


def inspect_index(source):
    if source.suffix.lower() != ".shapr" or source.stat().st_size > 32 * 1024**2:
        raise ValueError
    with zipfile.ZipFile(source) as archive:
        files = set()
        for item in archive.infolist():
            name = item.filename
            parts = name.removesuffix("/").split("/")
            if item.orig_filename != name or "\\" in name or any(x in ("", ".", "..") for x in parts):
                raise ValueError
            if name in files or item.flag_bits & 1:
                raise ValueError
            if not item.is_dir():
                files.add(name)
        if "workspace" not in files or not archive.getinfo("workspace").file_size:
            raise ValueError
    drawings = [f.lower() for f in files if f.startswith("drawings/")]
    dwg = sum(f.endswith(".dwg") for f in drawings)
    png = sum(f.endswith(".png") for f in drawings)
    return f"files={len(files)} dwg={dwg} png={png}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError, zipfile.BadZipFile, NotImplementedError):
        sys.exit("expected a single Shapr3D .shapr archive up to 32 MiB")
