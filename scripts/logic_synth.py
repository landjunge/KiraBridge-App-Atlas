"""List, read and set the Retro Synth parameters of the open Logic plug-in window.

Uses the macOS Accessibility API: no mouse, no coordinates, no playback.
The plug-in window must show the "Controls" view (German UI: "Regler").

    logic_synth.py list                 all parameters as JSON
    logic_synth.py get cutoff
    logic_synth.py set cutoff 0.800     numbers use the displayed unit, times ms
    logic_synth.py set filter_state Bypass

Writing is refused unless the open project name starts with "Atlas-"
(override with --project NAME for another copy of your own).
"""

import ctypes
import json
import re
import subprocess
import sys
import time
from ctypes import byref, c_bool, c_char_p, c_double, c_int32, c_long, c_void_p

cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
ax = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")


def _sig(function, result, *arguments):
    function.restype, function.argtypes = result, list(arguments)


_sig(cf.CFStringCreateWithCString, c_void_p, c_void_p, c_char_p, ctypes.c_uint32)
_sig(cf.CFStringGetCString, c_bool, c_void_p, c_char_p, c_long, ctypes.c_uint32)
_sig(cf.CFGetTypeID, ctypes.c_ulong, c_void_p)
for _name in ("CFString", "CFNumber", "CFBoolean", "CFArray"):
    _sig(getattr(cf, _name + "GetTypeID"), ctypes.c_ulong)
_sig(cf.CFNumberGetValue, c_bool, c_void_p, c_int32, c_void_p)
_sig(cf.CFNumberCreate, c_void_p, c_void_p, c_int32, c_void_p)
_sig(cf.CFBooleanGetValue, c_bool, c_void_p)
_sig(cf.CFArrayGetCount, c_long, c_void_p)
_sig(cf.CFArrayGetValueAtIndex, c_void_p, c_void_p, c_long)
_sig(ax.AXIsProcessTrusted, c_bool)
_sig(ax.AXUIElementCreateApplication, c_void_p, c_int32)
_sig(ax.AXUIElementCopyAttributeValue, c_int32, c_void_p, c_void_p, c_void_p)
_sig(ax.AXUIElementSetAttributeValue, c_int32, c_void_p, c_void_p, c_void_p)
_sig(ax.AXUIElementPerformAction, c_int32, c_void_p, c_void_p)

UTF8 = 0x08000100


def cfstr(text):
    return cf.CFStringCreateWithCString(None, text.encode(), UTF8)


def plain(ref):
    if not ref:
        return None
    kind = cf.CFGetTypeID(ref)
    if kind == cf.CFStringGetTypeID():
        buffer = ctypes.create_string_buffer(4096)
        ok = cf.CFStringGetCString(ref, buffer, 4096, UTF8)
        return buffer.value.decode() if ok else None
    if kind == cf.CFNumberGetTypeID():
        number = c_double()
        cf.CFNumberGetValue(ref, 13, byref(number))  # 13 = double
        return number.value
    if kind == cf.CFBooleanGetTypeID():
        return bool(cf.CFBooleanGetValue(ref))
    if kind == cf.CFArrayGetTypeID():
        return [cf.CFArrayGetValueAtIndex(ref, i) for i in range(cf.CFArrayGetCount(ref))]
    return ref


def attr(element, name):
    value = c_void_p()
    if ax.AXUIElementCopyAttributeValue(element, cfstr(name), byref(value)):
        return None
    return plain(value.value)


def press(element):
    return ax.AXUIElementPerformAction(element, cfstr("AXPress")) == 0


def walk(element, depth=0):
    yield element
    if depth < 12:
        for child in attr(element, "AXChildren") or []:
            yield from walk(child, depth + 1)


def slug(label):
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def number(text):
    found = re.search(r"-?\d+(\.\d+)?", text or "")
    return float(found.group()) if found else None


class Window:
    def __init__(self):
        if not ax.AXIsProcessTrusted():
            sys.exit("Bedienungshilfen-Zugriff fehlt für das aufrufende Programm.")
        found = subprocess.run(
            ["pgrep", "-x", "Logic Pro"], capture_output=True, text=True
        ).stdout.split()
        if not found:
            sys.exit("Logic Pro läuft nicht.")
        app = ax.AXUIElementCreateApplication(int(found[0]))
        windows = attr(app, "AXWindows") or []
        self.titles = [attr(w, "AXTitle") or "" for w in windows]
        for window in windows:
            elements = list(walk(window))
            if any(
                attr(e, "AXRole") == "AXStaticText" and attr(e, "AXValue") == "Retro Synth"
                for e in elements
            ):
                self.window = window
                return
        sys.exit('Kein offenes Retro-Synth-Fenster in der Ansicht "Regler" gefunden.')

    def parameters(self):
        section, result = "", {}
        # Walk again on every read: Logic rebuilds rows after a switch changes.
        for row in (e for e in walk(self.window) if attr(e, "AXRole") == "AXRow"):
            parts = [(attr(e, "AXRole"), e) for e in walk(row)]
            texts = [attr(e, "AXValue") for role, e in parts if role == "AXStaticText"]
            if not texts:
                continue
            controls = [
                (r, e)
                for r, e in parts
                if r in ("AXPopUpButton", "AXSlider", "AXCheckBox", "AXRadioButton")
            ]
            if not controls:
                section = texts[0]
                continue
            label = texts[0].rstrip(":")
            kind, element = controls[0]
            entry = {"id": slug(label), "name": label, "section": section}
            if kind == "AXSlider":
                shown = [
                    attr(e, "AXDescription") or attr(e, "AXValue")
                    for r, e in parts
                    if r == "AXGroup"
                ]
                shown = [s for s in shown if isinstance(s, str) and number(s) is not None]
                entry.update(
                    type="number",
                    value=shown[0].strip() if shown else None,
                    raw=attr(element, "AXValue"),
                    raw_min=attr(element, "AXMinValue"),
                    raw_max=attr(element, "AXMaxValue"),
                )
            elif kind == "AXPopUpButton":
                entry.update(type="choice", value=attr(element, "AXValue"))
            elif kind == "AXCheckBox":
                entry.update(type="switch", value=bool(attr(element, "AXValue")))
            else:
                names = [attr(e, "AXTitle") or attr(e, "AXDescription") for _, e in controls]
                active = [n for n, (_, e) in zip(names, controls) if attr(e, "AXValue")]
                entry.update(type="option", choices=names, value=(active or [None])[0])
            enabled = attr(element, "AXEnabled")
            entry["enabled"] = enabled is not False
            entry["_element"], entry["_controls"], entry["_row"] = element, controls, row
            result[entry["id"]] = entry
        return result


def public(entry):
    return {k: v for k, v in entry.items() if not k.startswith("_")}


def set_raw(element, raw):
    value = c_double(raw)
    ref = cf.CFNumberCreate(None, 13, byref(value))
    return ax.AXUIElementSetAttributeValue(element, cfstr("AXValue"), ref) == 0


def read(window, identifier):
    entry = window.parameters().get(identifier)
    if entry is None:
        sys.exit(f"Unbekannter oder gerade nicht vorhandener Parameter: {identifier}")
    return entry


TIMES = ("glide_ab_time", "filter_env_", "amp_env_")


def amount(identifier, text):
    """The displayed value as a number; times are always milliseconds."""
    value = number(text)
    if identifier.startswith(TIMES) and text.strip().endswith(" s"):
        return value * 1000
    return value


def shown_value(identifier, row):
    for element in walk(row):
        if attr(element, "AXRole") == "AXGroup":
            text = attr(element, "AXDescription") or attr(element, "AXValue")
            if isinstance(text, str) and number(text) is not None:
                if "Bar" in text or "/" in text:
                    sys.exit(f"{identifier} zeigt Notenwerte (Sync an): nicht setzbar.")
                return amount(identifier, text)
    sys.exit(f"{identifier}: kein Zahlenwert angezeigt.")


def step(slider, direction):
    raw = attr(slider, "AXValue")
    set_raw(slider, raw + direction)
    return attr(slider, "AXValue") != raw


def write_number(window, identifier, target):
    """A written slider value moves one step only, so go in blocks of steps.

    The block size follows the distance still to go, grows at most twofold (time
    sliders are far from linear) and shrinks to single steps near the target.
    """
    entry = read(window, identifier)
    slider, row = entry["_element"], entry["_row"]

    def shown():
        return shown_value(identifier, row)

    def move(direction, count):
        for _ in range(count):
            if not step(slider, direction):
                return False
        return True

    current = shown()
    if current == target:
        return
    # Some sliders run backwards (pulse width) and some show a new value only
    # after many steps, so probe for direction and resolution first.
    up = per = None
    for probe in (1, -1):
        if step(slider, probe):
            count = 1
            for more in (4, 16, 64):
                if shown() != current:
                    break
                move(probe, more)
                count += more
            new = shown()
            if new != current:
                up = probe if new > current else -probe
                per = abs(new - current) / count
                current = new
                break
    if up is None:
        sys.exit(f"{identifier}: Regler reagiert nicht.")
    size = 1
    for _ in range(200):
        if current == target:
            return
        direction = up if current < target else -up
        estimate = int(abs(target - current) / max(per, 1e-9) * 0.7)
        size = max(1, min(400, size * 2, estimate))
        moved = move(direction, size)
        new = shown()
        if new != current:
            per = abs(new - current) / size
        elif size == 1:  # one step does not change the display: take a few
            size = 8
            moved = move(direction, size)
            new = shown()
            if new == current:
                return
        if (new - target) * (current - target) < 0 and size == 1:
            if abs(current - target) < abs(new - target):
                step(slider, -direction)
            return  # the target lies between two steps: keep the nearer one
        if not moved and (target > new) == (direction == up):
            return  # end of the range
        current = new


def write_choice(window, entry, wanted):
    if not press(entry["_element"]):
        sys.exit("Das Auswahlmenü ließ sich nicht öffnen.")
    time.sleep(0.6)
    items = [e for e in walk(entry["_element"]) if attr(e, "AXRole") == "AXMenuItem"]
    match = [e for e in items if attr(e, "AXTitle") == wanted]
    if match:
        press(match[0])
        return
    offered = [attr(e, "AXTitle") for e in items]
    for child in attr(entry["_element"], "AXChildren") or []:
        ax.AXUIElementPerformAction(child, cfstr("AXCancel"))
    sys.exit(f"'{wanted}' wird nicht angeboten. Angeboten: {offered}")


def main(argv):
    project = "Atlas-"
    if "--project" in argv:
        at = argv.index("--project")
        project = argv[at + 1]
        del argv[at : at + 2]
    if not argv or argv[0] not in ("list", "get", "set"):
        sys.exit(__doc__)
    window = Window()
    if argv[0] == "list":
        entries = [public(e) for e in window.parameters().values()]
        print(json.dumps(entries, ensure_ascii=False, indent=1))
        return
    if argv[0] == "get":
        print(json.dumps(public(read(window, argv[1])), ensure_ascii=False))
        return
    identifier, wanted = argv[1], argv[2]
    if not any(t.startswith(project) for t in window.titles):
        sys.exit(f"Schreiben verweigert: kein offenes Projekt beginnt mit '{project}'.")
    entry = read(window, identifier)
    if not entry["enabled"]:
        sys.exit(f"{identifier} ist in diesem Modus nicht bedienbar.")
    before = entry["value"]
    if entry["type"] == "number":
        write_number(window, identifier, float(wanted))
    elif entry["type"] == "choice":
        write_choice(window, entry, wanted)
    elif entry["type"] == "switch":
        if (wanted.lower() in ("1", "on", "true", "an")) != entry["value"]:
            press(entry["_element"])
    else:
        if wanted not in entry["choices"]:
            sys.exit(f"Erlaubt: {entry['choices']}")
        press(entry["_controls"][entry["choices"].index(wanted)][1])
    time.sleep(0.5)
    after = read(window, identifier)["value"]
    print(json.dumps({"id": identifier, "before": before, "after": after}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
