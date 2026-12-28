#!/usr/bin/python3 -I
"""Inspect project header and version event without loading instrument or pattern data."""
import os
import re
import struct
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "header" or Path(sys.argv[2]).suffix.lower() != ".flp":
        sys.exit("expected header and an FL Studio project (.flp)")
    with Path(sys.argv[2]).open("rb") as stream:
        raw = stream.read(24)
        if len(raw) != 24:
            sys.exit("truncated FL Studio project")
        tag, size, kind, channels, ppq, payload, length, event, n = struct.unpack("<4sIHHH4sIBB", raw)
        if (tag != b"FLhd" or size != 6 or kind or not channels or not ppq or payload != b"FLdt"
                or os.fstat(stream.fileno()).st_size != length + 22 or event != 199 or not 1 <= n <= 40):
            sys.exit("unsupported or inconsistent FL Studio header")
        version = stream.read(n)
        if len(version) != n or not re.fullmatch(rb"[0-9]+(?:\.[0-9]+){1,3}\x00", version):
            sys.exit("invalid FL Studio version event")
    print(f"FL Studio {version[:-1].decode('ascii')} | Channels {channels} | PPQ {ppq} | Data bytes {length}")


if __name__ == "__main__":
    main()
