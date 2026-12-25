"""Write an empty, named multitrack Standard MIDI File as a Logic starting point.

The file holds track names and channels, and no notes. Logic drops a track without
any event, so each track carries one controller 119 (undefined, inaudible) with value 0.
A MIDI file cannot carry instruments, so Retro Synth is assigned inside Logic.
"""

import struct
import sys
from pathlib import Path

ROLES = ("Bass", "Akkorde", "Pad", "Lead", "Arp", "Pluck", "FX")


def varlen(value):
    out = [value & 0x7F]
    while value := value >> 7:
        out.insert(0, 0x80 | (value & 0x7F))
    return bytes(out)


def meta(kind, data):
    return b"\x00\xff" + bytes([kind]) + varlen(len(data)) + data


def chunk(events):
    body = events + meta(0x2F, b"")
    return b"MTrk" + struct.pack(">I", len(body)) + body


def build(roles=ROLES):
    # Tempo 120 and 4/4, the neutral values of a new project.
    tracks = [chunk(meta(0x51, (500000).to_bytes(3, "big")) + meta(0x58, b"\x04\x02\x18\x08"))]
    for channel, role in enumerate(roles):
        placeholder = b"\x00" + bytes([0xB0 | channel, 119, 0])
        tracks.append(chunk(meta(0x03, role.encode("ascii")) + placeholder))
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), 960) + b"".join(tracks)


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as handle:  # never overwrite an existing template
        handle.write(build())
    print(target)
