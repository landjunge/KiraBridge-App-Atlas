#!/usr/bin/python3 -I
"""Check Resolve Cube header dimensions, ranges and RGB rows without rendering."""
import math
import re
import sys
from pathlib import Path


def numbers(values, count):
    if len(values) != count or any("_" in v or not math.isfinite(float(v)) for v in values):
        raise ValueError
    return list(map(float, values))


def check(source):
    if source.suffix.lower() != ".cube" or source.stat().st_size > 32 * 1024**2:
        raise ValueError
    sizes, ranges = [], set()
    count = 0
    flags = set()
    with source.open(encoding="utf-8-sig") as src:
        for line in src:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, *args = line.split()
            if key in ("LUT_1D_SIZE", "LUT_3D_SIZE"):
                if count or len(args) != 1 or not re.fullmatch("[0-9]{1,5}", args[0]):
                    raise ValueError
                dim, size = int(key[4]), int(args[0])
                if not 2 <= size <= 65536 or len(sizes) >= 2 or (sizes and sizes[0][0] != 1):
                    raise ValueError
                sizes.append((dim, size))
            elif key in ("LUT_1D_INPUT_RANGE", "LUT_3D_INPUT_RANGE"):
                lo, hi = numbers(args, 2)
                if count or lo >= hi or not sizes or sizes[-1][0] != int(key[4]) or len(sizes) in ranges:
                    raise ValueError
                ranges.add(len(sizes))
            elif key in ("TITLE", "BMD_TITLE", "LUT_IN_VIDEO_RANGE", "LUT_OUT_VIDEO_RANGE"):
                if count or key in flags or bool(args) != key.endswith("TITLE"):
                    raise ValueError
                flags.add(key)
            else:
                numbers([key, *args], 3)
                count += 1
    if not sizes or count != sum(n**d for d, n in sizes):
        raise ValueError
    return " + ".join(f"{d}D {n}" for d, n in sizes) + f" | RGB rows {count}"


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "check":
            raise ValueError
        print(check(Path(source)))
    except (ValueError, OSError):
        sys.exit("Check .cube size (32 MiB), header, ranges, finite RGB values and row count")
