#!/usr/bin/python3 -I
"""Report components and signature status using the installed CLI."""
import subprocess
import sys
from pathlib import Path

SPKG = "/Applications/Suspicious Package.app/Contents/SharedSupport/spkg"


def inspect_index(source):
    if source.suffix.lower() != ".pkg" or not source.is_file():
        raise ValueError
    with source.open("rb") as stream:
        if stream.read(4) != b"xar!":
            raise ValueError
    reply = subprocess.run([SPKG, "-q", "-w", "0", "-s", "-p", str(source.resolve())],
                           timeout=12, capture_output=True, check=True)
    if not reply.stdout.strip():
        raise ValueError
    return reply.stdout


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        sys.stdout.buffer.write(inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError, subprocess.SubprocessError):
        sys.exit("Expected a flat .pkg file readable by Suspicious Package")
