#!/usr/bin/python3 -I
"""Compare the two declared capacities without following any referenced file."""
import re
import struct
import sys
from pathlib import Path


def capacity(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError
    with path.open("rb") as stream:
        head = stream.read(512)
        if len(head) != 512:
            raise ValueError
        magic, version, flags, sectors, grain, offset, length = struct.unpack_from("<4sIIQQQQ", head)
        if (magic != b"KDMV" or version != 1 or flags != 3 or not sectors or not grain
                or offset != 1 or not 1 <= length <= 128):
            raise ValueError
        raw = stream.read(length * 512)
    if len(raw) != length * 512:
        raise ValueError
    lines = [x.strip() for x in raw.rstrip(b"\0").splitlines()]
    if [x for x in lines if x.startswith(b"createType")] != [b'createType="monolithicSparse"']:
        raise ValueError
    extent, = [x for x in lines if x.startswith((b"RW ", b"RDONLY ", b"NOACCESS "))]
    match = re.fullmatch(rb'RW ([0-9]{1,20}) SPARSE "[^"\x00]+"', extent)
    if not match or int(match[1]) != sectors:
        raise ValueError
    return sectors * 512


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(f"{capacity(Path(sys.argv[2]))} bytes")
    except (ValueError, OSError):
        sys.exit("Expected matching VMware Fusion monolithicSparse v1 header and descriptor")
