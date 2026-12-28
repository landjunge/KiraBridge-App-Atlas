#!/usr/bin/python3 -I
"""Report the musical settings from a selected alternative's MetaData.plist."""
import plistlib
import re
import sys
from pathlib import Path


def report(d):
    if not isinstance(d, dict):
        raise TypeError
    bpm = d["BeatsPerMinute"]
    if type(bpm) not in (int, float) or not 0 < bpm < 1000:
        raise ValueError
    tracks, rate, num, den = (d[k] for k in ("NumberOfTracks", "SampleRate",
                                             "SongSignatureNumerator", "SongSignatureDenominator"))
    if not all(type(v) is int and v > 0 for v in (tracks, rate, num, den)):
        raise ValueError
    key, mode = d["SongKey"], d["SongGenderKey"]
    if not re.fullmatch("[A-G][#b♭♯]?", key) or mode not in ("major", "minor"):
        raise ValueError
    return f"{tracks} tracks | {rate} Hz | {bpm} BPM | {num}/{den} | {key} {mode}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "info":
            raise ValueError
        with Path(sys.argv[2]).open("rb") as stream:
            raw = stream.read(5000001)
        if len(raw) > 5000000:
            raise ValueError
        print(report(plistlib.loads(raw)))
    except (ValueError, KeyError, TypeError, OSError, plistlib.InvalidFileException):
        sys.exit("expected a GarageBand MetaData.plist with project settings")
