#!/usr/bin/python3 -I
"""Read only structural metadata. A tempo copy changes one numeric XML attribute."""

import gzip
import re
import sys
import zlib
from collections import Counter
from pathlib import Path
from xml.parsers import expat

LIMIT = 32 * 1024 * 1024
BASE = ("Ableton", "LiveSet")
TEMPO = BASE + ("MainTrack", "DeviceChain", "Mixer", "Tempo", "Manual")


def reject(*args):
    raise ValueError("unsupported Live Set")


def inspect(data):
    parser = expat.ParserCreate("UTF-8")
    stack, counts, positions = [], Counter(), []

    def start(name, attrs):
        stack.append(name)
        if len(stack) > 128:
            reject()
        path = tuple(stack)
        if len(stack) == 1 and (name != "Ableton" or
                                not attrs.get("MinorVersion", "").startswith("12.")):
            reject()
        if path in (BASE, BASE + ("MainTrack",), BASE + ("Tracks",), BASE + ("Scenes",)):
            counts[name] += 1
        if path[:-1] == BASE + ("Tracks",) and name.endswith("Track") and name != "MainTrack":
            counts[name] += 1
        if path == BASE + ("Scenes", "Scene"):
            counts["Scene"] += 1
        if path == TEMPO:
            pos = parser.CurrentByteIndex
            match = re.match(rb'<Manual\s+Value="([0-9]+(?:\.[0-9]+)?)"\s*/>', data[pos:pos+128])
            if not match or positions:
                reject()
            positions.append((pos + match.start(1), pos + match.end(1)))

    parser.StartDoctypeDeclHandler = reject
    parser.StartElementHandler = start
    parser.EndElementHandler = lambda name: stack.pop()
    parser.Parse(data, True)
    if not positions or any(counts[k] != 1 for k in ("LiveSet", "MainTrack", "Tracks", "Scenes")):
        reject()
    first, last = positions[0]
    tempo = data[first:last].decode("ascii")
    if not 20 <= float(tempo) <= 999:
        reject()
    summary = " ".join(f"{key}={counts[key]}" for key in
                       ("MidiTrack", "AudioTrack", "ReturnTrack", "GroupTrack", "Scene"))
    return f"{summary} BPM={tempo}\n", first, last


def convert(args):
    if len(args) not in (2, 3):
        reject()
    path = Path(args[1])
    if path.suffix.lower() != ".als" or not path.is_file() or path.stat().st_size > LIMIT:
        reject()
    with gzip.open(path) as source:
        data = source.read(LIMIT + 1)
    if len(data) > LIMIT:
        reject()
    report, first, last = inspect(data)
    if args[0] == "summary" and len(args) == 2:
        return report.encode()
    if (args[0] != "tempo" or len(args) != 3 or not re.fullmatch("[0-9]{2,3}", args[2])
            or not 20 <= int(args[2]) <= 999):
        reject()
    updated = data[:first] + str(int(args[2])).encode() + data[last:]
    inspect(updated)
    return gzip.compress(updated, mtime=0)


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(convert(sys.argv[1:]))
    except (ValueError, EOFError, OSError, zlib.error, expat.ExpatError):
        sys.exit("Expected a supported Live 12 .als set and a valid operation")
