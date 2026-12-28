#!/usr/bin/python3 -I
"""Read back settings on an isolated EZmix instance without opening any devices."""
import ctypes as c
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "check":
        sys.exit("expected check and a text file")
    with Path(sys.argv[2]).open("rb") as stream:
        data = stream.read(65)
    parts = data.split()
    if len(data) > 64 or len(parts) != 4 or not all(p.isdigit() and int(p) <= 100 for p in parts):
        sys.exit("expected Shape1 Shape2 Output Input as four whole percentages (0-100)")
    values = [int(p) for p in parts]
    lib = c.CDLL("/System/Library/Frameworks/AudioToolbox.framework/AudioToolbox")
    ptr, u32, real = c.c_void_p, c.c_uint32, c.c_float

    def bind(name, result, *args):
        f = getattr(lib, name)
        f.argtypes, f.restype = args, result
        return f

    find = bind("AudioComponentFindNext", ptr, ptr, ptr)
    version = bind("AudioComponentGetVersion", c.c_int32, ptr, c.POINTER(u32))
    create = bind("AudioComponentInstanceNew", c.c_int32, ptr, c.POINTER(ptr))
    dispose = bind("AudioComponentInstanceDispose", c.c_int32, ptr)
    write = bind("AudioUnitSetParameter", c.c_int32, ptr, u32, u32, u32, real, u32)
    read = bind("AudioUnitGetParameter", c.c_int32, ptr, u32, u32, u32, c.POINTER(real))
    desc = (u32 * 5)(*(int.from_bytes(t, "big") for t in (b"aufx", b"EZmx", b"Toon")), 0, 0)
    component = find(None, desc)
    unit, build = ptr(), u32()
    if (not component or find(component, desc) or version(component, c.byref(build))
            or build.value != 0x20204 or create(component, c.byref(unit)) or not unit):
        sys.exit("required Toontrack EZmix Audio Unit 2.2.4 unavailable or ambiguous")
    try:
        for i, v in enumerate(values):
            if write(unit, i, 0, 0, v / 100, 0):
                sys.exit("parameter write failed")
        lines = []
        for i, name in enumerate(("Shape1", "Shape2", "Output", "Input")):
            actual = real()
            if read(unit, i, 0, 0, c.byref(actual)) or not abs(actual.value - values[i] / 100) < 0.0001:
                sys.exit("parameter readback failed")
            lines.append(f"{name} {round(actual.value * 100)}%")
    finally:
        dispose(unit)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
