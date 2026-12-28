#!/usr/bin/python3 -I
"""Read four conventional iControls Pro layers without accessing a MIDI port."""
import json
import sys
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(16385)
    if len(raw) > 16384:
        raise ValueError
    tokens = raw.decode("utf-8-sig").split()
    if len(tokens) != 628 or not all(t.isascii() and t.isdecimal() for t in tokens):
        raise ValueError
    data = list(map(int, tokens))
    rows = []
    for i in range(4):
        layer = data[i * 157:][:157]
        if layer[:6] != [240, 29, 3, 0, 60, i] or layer[-1] != 247:
            raise ValueError
        if max(layer[6:-1]) > 127 or layer[154] > 5 or layer[155] > 1:
            raise ValueError
        controls = {}
        for tag in (*range(1, 67), 70):
            channel = layer[tag + 5] + 1
            if channel > 16:
                raise ValueError
            controls[tag] = [channel, layer[tag + 75]]
        rows.append({"mode": layer[154], "status": layer[155], "controls": controls})
    return rows


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(json.dumps(inspect_index(Path(sys.argv[2])), ensure_ascii=False))
    except (ValueError, OSError):
        sys.exit("expected four valid iControls Pro layers")
