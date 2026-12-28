#!/usr/bin/python3 -I
"""Read only local, unencrypted, single-file DMG metadata."""
import plistlib
import subprocess
import sys
import tempfile
from pathlib import Path


def report(source):
    if source.suffix.lower() != ".dmg" or not 512 <= source.stat().st_size <= 128 * 1024**2:
        raise ValueError
    with source.open("rb") as f:
        data = f.read(128 * 1024**2 + 1)
    if not 512 <= len(data) <= 128 * 1024**2:
        raise ValueError
    trailer = data[-512:]
    if trailer[:4] != b"koly" or int.from_bytes(trailer[60:64], "big") != 1:
        raise ValueError
    with tempfile.TemporaryDirectory() as work:
        image = Path(work) / "single.dmg"
        image.write_bytes(data)
        proc = subprocess.run(["/usr/bin/hdiutil", "imageinfo", "-plist", "-stdinpass", image],
                              input=b"", check=True, timeout=10, capture_output=True)
    data = plistlib.loads(proc.stdout)
    if data["Properties"]["Encrypted"] is not False:
        raise ValueError
    size = data["Size Information"]
    return f"{data['Format']} | {size['Sector Count']} sectors | {size['Total Bytes']} B"


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "report":
            raise ValueError
        print(report(Path(source)))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError, plistlib.InvalidFileException):
        sys.exit("Expected one unencrypted UDIF .dmg up to 128 MiB")
