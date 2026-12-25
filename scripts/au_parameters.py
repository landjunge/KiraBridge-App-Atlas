"""Read the parameters every installed Audio Unit instrument declares to its host.

No Logic, no window, no audio: the unit is instantiated and asked for its
parameter list; it is never initialised or rendered and receives no MIDI.

    au_parameters.py list                 installed instruments
    au_parameters.py read TYPE SUB MANU   one instrument as JSON
    au_parameters.py cards DIR            one card per instrument (own process each)
"""

import ctypes
import json
import re
import subprocess
import sys
import tempfile
from ctypes import POINTER, byref, c_char, c_char_p, c_float, c_long, c_uint32, c_void_p
from pathlib import Path

cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
at = ctypes.CDLL("/System/Library/Frameworks/AudioToolbox.framework/AudioToolbox")


class Description(ctypes.Structure):
    _fields_ = [(n, c_uint32) for n in ("type", "sub", "manu", "flags", "mask")]


class Info(ctypes.Structure):
    _fields_ = [
        ("name", c_char * 52), ("unit_name", c_void_p), ("clump", c_uint32),
        ("cf_name", c_void_p), ("unit", c_uint32), ("min", c_float),
        ("max", c_float), ("default", c_float), ("flags", c_uint32),
    ]


def _sig(function, result, *arguments):
    function.restype, function.argtypes = result, list(arguments)


_sig(cf.CFStringGetCString, ctypes.c_bool, c_void_p, c_char_p, c_long, c_uint32)
_sig(cf.CFArrayGetCount, c_long, c_void_p)
_sig(cf.CFArrayGetValueAtIndex, c_void_p, c_void_p, c_long)
_sig(at.AudioComponentFindNext, c_void_p, c_void_p, POINTER(Description))
_sig(at.AudioComponentGetDescription, ctypes.c_int32, c_void_p, POINTER(Description))
_sig(at.AudioComponentCopyName, ctypes.c_int32, c_void_p, POINTER(c_void_p))
_sig(at.AudioComponentGetVersion, ctypes.c_int32, c_void_p, POINTER(c_uint32))
_sig(at.AudioComponentInstanceNew, ctypes.c_int32, c_void_p, POINTER(c_void_p))
_sig(at.AudioUnitGetPropertyInfo, ctypes.c_int32, c_void_p, c_uint32, c_uint32,
     c_uint32, POINTER(c_uint32), c_void_p)
_sig(at.AudioUnitGetProperty, ctypes.c_int32, c_void_p, c_uint32, c_uint32,
     c_uint32, c_void_p, POINTER(c_uint32))

UNITS = {1: "indexed", 2: "boolean", 3: "percent", 4: "s", 5: "frames", 6: "phase",
         7: "rate", 8: "Hz", 9: "cents", 10: "semitones", 11: "midi_note",
         12: "midi_cc", 13: "dB", 14: "linear_gain", 15: "degrees", 16: "crossfade",
         17: "fader", 18: "pan", 19: "m", 20: "abs_cents", 21: "octaves",
         22: "bpm", 23: "beats", 24: "ms", 25: "ratio", 26: "custom"}


def four(text):
    return int.from_bytes(text.encode("mac_roman"), "big")


def code(number):
    return number.to_bytes(4, "big").decode("mac_roman")


def string(ref):
    buffer = ctypes.create_string_buffer(1024)
    if ref and cf.CFStringGetCString(ref, buffer, 1024, 0x08000100):
        return buffer.value.decode("utf-8", "replace")
    return None


def components(kind="aumu"):
    wanted, component = Description(four(kind), 0, 0, 0, 0), None
    while True:
        component = at.AudioComponentFindNext(component, byref(wanted))
        if not component:
            return
        found, name, version = Description(), c_void_p(), c_uint32()
        at.AudioComponentGetDescription(component, byref(found))
        at.AudioComponentCopyName(component, byref(name))
        at.AudioComponentGetVersion(component, byref(version))
        v = version.value
        yield component, {
            "type": code(found.type), "subtype": code(found.sub),
            "manufacturer": code(found.manu), "name": string(name.value),
            "version": f"{v >> 16}.{(v >> 8) & 255}.{v & 255}",
        }


def prop(unit, identifier, element, holder, size=None):
    length = c_uint32(size or ctypes.sizeof(holder))
    status = at.AudioUnitGetProperty(unit, identifier, 0, element, byref(holder), byref(length))
    return None if status else length.value


def read(kind, sub, manu):
    for component, head in components(kind):
        if (head["subtype"], head["manufacturer"]) == (sub, manu):
            break
    else:
        sys.exit("Instrument nicht gefunden.")
    unit = c_void_p()
    status = at.AudioComponentInstanceNew(component, byref(unit))
    if status:
        sys.exit(f"Instanz nicht erzeugt: OSStatus {status}")
    size = c_uint32()
    at.AudioUnitGetPropertyInfo(unit, 3, 0, 0, byref(size), None)  # parameter list
    ids = (c_uint32 * (size.value // 4))()
    if size.value and prop(unit, 3, 0, ids, size.value) is None:
        sys.exit("Parameterliste nicht lesbar.")
    parameters = []
    for identifier in ids:
        info = Info()
        if prop(unit, 4, identifier, info) is None:
            continue
        name = string(info.cf_name) if info.flags & (1 << 27) else None
        entry = {
            "au_id": identifier,
            "name": name or info.name.decode("utf-8", "replace"),
            "unit": UNITS.get(info.unit), "min": round(info.min, 6),
            "max": round(info.max, 6), "default": round(info.default, 6),
            "writable": bool(info.flags & (1 << 31)),
        }
        if info.unit == 1 and info.max - info.min <= 256:
            values = c_void_p()
            if prop(unit, 16, identifier, values) is not None and values.value:
                entry["choices"] = [
                    string(cf.CFArrayGetValueAtIndex(values.value, i))
                    for i in range(cf.CFArrayGetCount(values.value))
                ]
        parameters.append(entry)
    return {**head, "parameters": parameters}


PLACEHOLDER = re.compile(r"(param\s*|#)?\d+", re.I)
# Left out on request: not licensed on this Mac.
SKIP_NAMES = ("MiniGrand",)


def card(data):
    named = sum(not PLACEHOLDER.fullmatch(p["name"] or "0") for p in data["parameters"])
    return {
        "schema": "kb-synthcard/1",
        "instrument": data["name"],
        "host": "Audio Unit",
        "component": {k: data[k] for k in ("type", "subtype", "manufacturer", "version")},
        "evidence": {
            "parameters": "declared_by_plugin",
            "read_in_logic": "not_tested",
            "write_in_logic": "not_tested",
            "audible": "not_tested",
        },
        "parameter_count": len(data["parameters"]),
        "named_parameter_count": named,
        "parameters": data["parameters"],
    }


def main(argv):
    if argv[:1] == ["list"]:
        print(json.dumps([head for _, head in components()], ensure_ascii=False, indent=1))
    elif argv[:1] == ["read"] and len(argv) in (4, 5):
        data = read(*argv[1:4])
        Path(argv[4]).write_text(json.dumps(data, ensure_ascii=False)) if len(argv) == 5 else print(
            json.dumps(data, ensure_ascii=False))
    elif argv[:1] == ["cards"] and len(argv) == 2:
        target = Path(argv[1])
        target.mkdir(parents=True, exist_ok=True)
        index = []
        for _, head in list(components()):
            row = dict(head)
            if any(n in head["name"] for n in SKIP_NAMES):
                row.update(card=None, error="nicht lizenziert, ausgelassen")
                index.append(row)
                continue
            try:
                with tempfile.TemporaryDirectory() as folder:
                    result = Path(folder) / "unit.json"
                    run = subprocess.run(
                        [sys.executable, __file__, "read", head["type"], head["subtype"],
                         head["manufacturer"], str(result)],
                        capture_output=True, text=True, errors="replace", timeout=180,
                    )
                    if not result.exists():
                        last = (run.stderr.strip().splitlines() or ["keine Ausgabe"])[-1]
                        raise RuntimeError(f"exit {run.returncode}: {last[:160]}")
                    data = json.loads(result.read_text())
                file = re.sub(r"[^a-z0-9]+", "-", data["name"].lower()).strip("-") + ".json"
                (target / file).write_text(
                    json.dumps(card(data), ensure_ascii=False, indent=1) + "\n")
                row.update(card=file, parameter_count=len(data["parameters"]))
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                row.update(card=None, error="Zeitlimit 180 s" if isinstance(error, subprocess.TimeoutExpired)
                           else str(error)[:200])
            print(row["name"], row.get("parameter_count"), row.get("error", ""), flush=True)
            index.append(row)
        (target / "index.json").write_text(
            json.dumps(index, ensure_ascii=False, indent=1) + "\n")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
