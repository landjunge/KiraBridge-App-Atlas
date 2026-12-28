#!/usr/bin/python3 -I
"""Compare CCC's file details with stat before reporting byte counts."""
import re
import subprocess
import sys
from pathlib import Path

CCC = "/Applications/Carbon Copy Cloner.app/Contents/MacOS/ccc"


def sizes(source):
    if not source.is_file() or source.is_symlink() or any(c in str(source) for c in "\r\n"):
        raise ValueError
    before = source.stat()
    proc = subprocess.run([CCC, "--details", source.absolute()], check=True, capture_output=True, timeout=5)

    def number(label):
        value, = re.findall(rb"^" + label + rb":[ \t]+([0-9]+)$", proc.stdout, re.M)
        return int(value)

    info = number(b"Inode"), number(b"Logical size"), number(b"Physical size")
    after = source.stat()
    for s in (before, after):
        if info != (s.st_ino, s.st_size, s.st_blocks * 512) or s.st_ctime_ns != before.st_ctime_ns:
            raise ValueError
    return f"Logical bytes: {info[1]}\nAllocated bytes: {info[2]}"


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "sizes":
            raise ValueError
        print(sizes(Path(source)))
    except (ValueError, OSError, subprocess.SubprocessError):
        sys.exit("Expected an existing regular file with consistent CCC and filesystem sizes")
