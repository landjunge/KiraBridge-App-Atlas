#!/usr/bin/python3 -I
"""Read the shipped color presets, independent of user sessions and settings."""
import plistlib
import sys
from pathlib import Path

PRESETS = Path("/Applications/iTerm.app/Contents/Resources/ColorPresets.plist")


def color(item):
    values = [float(item[k + " Component"]) for k in ("Red", "Green", "Blue")]
    if not all(0 <= v <= 1 for v in values):
        raise ValueError
    return item.get("Color Space", "default") + " #" + "".join(f"{round(v * 255):02X}" for v in values)


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(129)
    key = raw.decode("utf-8-sig").strip()
    if not key or len(raw) > 128 or PRESETS.resolve(strict=True) != PRESETS:
        raise ValueError
    with PRESETS.open("rb") as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise ValueError
    presets = plistlib.loads(data)
    lines = []
    for name in sorted(presets) if key == "all" else [key]:
        item = presets[name]
        fg = color(item["Foreground Color"])
        bg = color(item["Background Color"])
        lines.append(f"{name}: {fg} / {bg}")
    return "\n".join(lines)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, KeyError, TypeError, OSError, plistlib.InvalidFileException):
        sys.exit("expected an exact built-in iTerm preset name or all")
