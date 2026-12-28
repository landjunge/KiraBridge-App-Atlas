#!/usr/bin/python3 -I
"""Decode one bounded XZ stream. Reject trailing data before emitting anything."""
import lzma
import sys
from pathlib import Path

LIMIT = 16 * 1024 * 1024


def unpack(source):
    with source.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=64 * 1024 * 1024)
    data = decoder.decompress(raw, max_length=LIMIT + 1)
    if len(data) > LIMIT or not decoder.eof or decoder.unused_data:
        raise ValueError
    return data


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "unpack":
            raise ValueError
        sys.stdout.buffer.write(unpack(Path(sys.argv[2])))
    except (ValueError, lzma.LZMAError, OSError):
        sys.exit("expected one complete XZ stream, input and output up to 16 MiB")
