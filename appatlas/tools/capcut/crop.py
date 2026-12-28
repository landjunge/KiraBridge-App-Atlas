#!/usr/bin/python3 -I
"""Crop a still to the largest exact centered rectangle for an installed preset."""
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

PRESETS = Path("/Applications/CapCut.app/Contents/Resources/video_template_ratio.json")


def crop(mode, source):
    if source.suffix.lower() != ".png" or not 32 < source.stat().st_size <= 16 * 1024**2:
        raise ValueError
    with source.open("rb") as f:
        header = f.read(24)
    if header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError
    w, h = struct.unpack(">II", header[16:])
    if w * h > 16000000:
        raise ValueError
    a, b = {"portrait": (9, 16), "landscape": (16, 9), "square": (1, 1)}[mode]
    preset, = [r for r in json.loads(PRESETS.read_bytes()) if r["desc"] == f"{a}:{b}"]
    scale = min(w // a, h // b)
    if not scale or abs(preset["ratio"] - a / b) > 0.005:
        raise ValueError
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "clip.png"
        subprocess.run(["/usr/bin/sips", "-c", str(b * scale), str(a * scale),
                        source.absolute(), "--out", target], timeout=10, capture_output=True, check=True)
        data = target.read_bytes()
        if data[16:24] != struct.pack(">II", a * scale, b * scale):
            raise ValueError
        return data


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        sys.stdout.buffer.write(crop(mode, Path(source)))
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError):
        sys.exit("Check CapCut preset and PNG dimensions (up to 16 MiB and 16 MP)")
