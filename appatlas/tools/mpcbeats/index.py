#!/usr/bin/python3 -I
"""Summarize controller assignments, ignoring device initialization messages."""
import sys
from pathlib import Path
from xml.parsers import expat


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(2097153)
    if len(raw) > 2097152 or b"\0" in raw or source.suffix.lower() != ".xmm":
        raise ValueError
    text = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError
    stack, rows, pair = [], [], {}

    def start(tag, attrs):
        if not stack and tag != "MidiLearnMap_":
            raise ValueError
        if tag == "pairing":
            if stack != ["MidiLearnMap_"]:
                raise ValueError
            pair.clear()
        if stack and stack[-1] == "pairing":
            if tag in pair or tag not in {"Target_", "Mapping_"}:
                raise ValueError
            pair[tag] = attrs
        stack.append(tag)

    def end(tag):
        stack.pop()
        if tag != "pairing":
            return
        target = int(pair["Target_"]["Target_control"])
        item = pair["Mapping_"]
        channel = int(item["Mapping_channel"])
        data = int(item["Mapping_data1"])
        reverse = int(item["Mapping_reverse"])
        if target < 0 or channel not in range(-1, 17) or data not in range(128) or reverse not in (0, 1):
            raise ValueError
        rows.append((target, channel, reverse))

    # Some vendor files contain a literal base64:payload attribute without xmlns.
    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(text, True)
    if not rows:
        raise ValueError
    targets, channels, reverse = zip(*rows)
    return (f"pairs={len(rows)} targets={len(set(targets))} "
            f"channel_values={len(set(channels))} reversed={sum(reverse)}")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, KeyError, expat.ExpatError, OSError):
        sys.exit("expected MPC Beats UTF-8 XMM with controller pairs up to 2 MiB")
