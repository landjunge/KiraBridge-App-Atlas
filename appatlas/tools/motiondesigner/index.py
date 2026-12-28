#!/usr/bin/python3 -I
"""Use the shared MOV reader against Motion Designer's own assets."""
import importlib.util
import struct
import sys
from pathlib import Path

if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "intromate" / "index.py"
    spec = importlib.util.spec_from_file_location("clip_reader", path)
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    reader.BASE = Path("/Applications/Motion Designer.app/Contents/Resources/Footage/Movies")
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(reader.inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError, struct.error):
        sys.exit("expected exact Motion Designer clip name without .mov or all")
