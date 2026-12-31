"""The adapter routes `macos.logic.keys`: Logic's own key commands, by name.

Logic stores each key under a command number. `logic_key_names` holds number, area and name;
the keys are read from Logic's preferences for every call, so a changed key simply counts.
Keys go to Logic itself and no window opens. Global commands work while Logic is in the
background; for all others it comes to the front.

A sent key proves nothing. The project window is compared with how it was; without a visible
change the answer is "sent_not_confirmed". Observe then, do not repeat.
"""

import ctypes
import plistlib
import re
import subprocess
import time
from ctypes import c_bool, c_int32, c_long, c_uint8, c_uint16, c_uint32, c_uint64, c_void_p
from collections import Counter
from functools import lru_cache
from pathlib import Path

from . import logic_live as live
from . import logic_adapter, logic_tracks
from . import logic_key_names as names
from .jxa import Blocked
from .logic_live import LogicError, attr, kids, label, walk
from .logic_write import NothingWritten, _prepare, _string
from .schema import digest

ADAPTER = "macos.logic.keys"
Uncertain = logic_adapter.Uncertain
MOST = 100
HINT = r"\s{2,}(?=[⌃⌥⇧⌘\S]{1,6}$)"
WAIT = 0.8  # seconds for a visible change
PROGRAM = 128  # key codes from here on exist on no keyboard
GLOBAL = "Globale Befehle"
_EVERYWHERE = (GLOBAL, "Verschiedene Fenster", "Spuren und Editoren im Hauptfenster",
               "Anzeigen, die die Zeitskala anzeigen")
_EDITOR = (*_EVERYWHERE, "Verschiedene Editoren", "Anzeigen, die Automation anzeigen")
# Part of Logic with the focus: the areas whose commands take keys there.
ACTIVE = {
    "Spuren": (*_EVERYWHERE, "Spuren im Hauptfenster", "Anzeigen, die Automation anzeigen",
               "Fenster, die Audiodateien anzeigen"),
    "Live Loops": (*_EVERYWHERE, "Live Loops-Raster"),
    "Mixer": (GLOBAL, "Mixer", "Verschiedene Fenster"),
    "Pianorolle": (*_EDITOR, "Pianorolle"),
    "Notation": (*_EDITOR, "Notationseditor"),
    "Event": (*_EDITOR, "Event-Editor"),
    "Step Sequencer": (*_EDITOR, "Step Sequencer"),
    "Schritteditor": (*_EDITOR, "Schritteditor"),
    "Spur": (*_EDITOR, "Fenster, die Audiodateien anzeigen"),
    "Datei": (*_EDITOR, "Audiodateieditor", "Fenster, die Audiodateien anzeigen"),
    "Smart Tempo": (*_EDITOR, "Smart Tempo-Editor"),
    "Smart Controls": (GLOBAL, "Verschiedene Fenster", "Smart Controls"),
    "Projekt": (GLOBAL, "Verschiedene Fenster", "Projektaudio",
                "Fenster, die Audiodateien anzeigen"),
    "Bibliothek": (GLOBAL, "Verschiedene Fenster", "Bibliothek"),
    "Environment": (*_EDITOR, "MIDI-Umgebung"),
}
# The global command that shows the editor an area belongs to.
OPEN = {area: f"{editor} ein-/ausblenden" for area, editor in {
    "Mixer": "Mixer", "Pianorolle": "Pianorolle", "Notationseditor": "Notationseditor",
    "Event-Editor": "Event-Liste", "Step Sequencer": "Step Sequencer",
    "Schritteditor": "Schritteditor", "Audiodateieditor": "Audiodateieditor",
    "Smart Controls": "Smart Controls", "Projektaudio": "Projektaudio",
    "Bibliothek": "Bibliothek", "MIDI-Umgebung": "Environment",
    "Verschiedene Editoren": "Pianorolle"}.items()}
AREAS = {area for areas in ACTIVE.values() for area in areas}
VALUES = {"AXCheckBox", "AXRadioButton", "AXSlider", "AXStaticText", "AXPopUpButton",
          "AXTextField", "AXValueIndicator", "AXMenuButton", "AXGroup", "AXButton"}
# Deleting, recording, replacing, undoing, closing: only through run_risky_command.
RISKY = re.compile(
    r"lösch|entfern|verwerf|zurücksetz|aufnahme|aufnehm|widerruf|wiederhol|ausschneid|"
    r"herausschneid|ersetz|überschreib|beenden|schließen|leeren|bereinig|konvertier|"
    r"normalis|zusammenf|reduzier|trimm|destruktiv|initialis|zurück zur gesicherten|"
    r"zur letzten gesicherten|einsetzen|aufräumen|alle spuren|aller spuren", re.I)
MODIFIERS = {"⌃": 0x40000, "⌥": 0x80000, "⇧": 0x20000, "⌘": 0x100000}
SPECIAL = {"˽": 49, "↩": 36, "⇥": 48, "⌫": 51, "⌦": 117, "←": 123, "→": 124, "↓": 125,
           "↑": 126, "⇞": 116, "⇟": 121, "⤒": 115, "⤓": 119}
STORED = {1: 0x20000, 4: 0x40000, 8: 0x80000, 32: 0x100000}  # Logic's own modifier bits
# Characters Logic stores for keys without a letter.
CHARS = {32: "˽", 13: "↩", 9: "⇥", 8: "⌫", 127: "⌫", 0xF700: "↑", 0xF701: "↓", 0xF702: "←",
         0xF703: "→", 0xF728: "⌦", 0xF729: "⤒", 0xF72B: "⤓", 0xF72C: "⇞", 0xF72D: "⇟"}
PAD = {65, 67, 69, 75, 76, 78, 81, *range(82, 93)} - {90}
KEYPAD = "0123456789+-*/=⌅"  # the window shows keypad and main keys alike


def fingerprint():
    """This file, the command names and everything of the live adapter it is built on."""
    data = b"".join(Path(f).read_bytes().replace(b"\r\n", b"\n")
                    for f in (__file__, names.__file__))
    return digest(data + logic_adapter.fingerprint().encode())


def _plain(text):
    """A command's name without the marks Logic adds: hard spaces, "…" and the closing "*"."""
    return re.sub(r"\s*(…|\*|\s)+$", "", (text or "").replace("\xa0", " ")).strip()


def _cap(char):
    return char.upper() if len(char.upper()) == 1 else char  # "ß" stays


def _layout():
    """{character: key code} of the current keyboard layout, unshifted."""
    carbon = ctypes.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
    core = live._cf
    carbon.TISCopyCurrentKeyboardLayoutInputSource.restype = c_void_p
    carbon.TISGetInputSourceProperty.restype = c_void_p
    carbon.TISGetInputSourceProperty.argtypes = [c_void_p, c_void_p]
    core.CFDataGetBytePtr.restype = c_void_p
    core.CFDataGetBytePtr.argtypes = [c_void_p]
    carbon.LMGetKbdType.restype = c_uint8
    carbon.UCKeyTranslate.argtypes = [
        c_void_p, c_uint16, c_uint16, c_uint32, c_uint32, c_uint32,
        ctypes.POINTER(c_uint32), c_long, ctypes.POINTER(c_long), ctypes.POINTER(c_uint16)]
    source = carbon.TISCopyCurrentKeyboardLayoutInputSource()
    data = source and carbon.TISGetInputSourceProperty(
        source, c_void_p.in_dll(carbon, "kTISPropertyUnicodeKeyLayoutData"))
    if not data:
        raise NothingWritten("keyboard_layout_unknown")
    table, found = core.CFDataGetBytePtr(data), {}
    for code in range(51):
        dead, count, text = c_uint32(0), c_long(0), (c_uint16 * 4)()
        carbon.UCKeyTranslate(table, code, 3, 0, carbon.LMGetKbdType(), 1,  # 3: display, no dead keys
                              ctypes.byref(dead), 4, ctypes.byref(count), text)
        if count.value == 1:
            found.setdefault(_cap(chr(text[0])), code)
    return found


def parse(shown, layout):
    """(key code, flags) for a key as Logic shows it, e.g. "⌥⇧R"."""
    flags, rest = 0, shown
    while rest[:1] in MODIFIERS and len(rest) > 1:
        flags |= MODIFIERS[rest[0]]
        rest = rest[1:]
    if rest in KEYPAD and not flags & MODIFIERS["⌘"]:
        raise NothingWritten("keypad_or_main_key_unclear")
    if rest in SPECIAL:
        # Cursor and navigation keys carry the fn flag, arrows also the keypad flag.
        extra = 0xA00000 if rest in "←→↑↓" else 0x800000 if rest in "⌦⇞⇟⤒⤓" else 0
        return SPECIAL[rest], flags | extra
    code = layout.get(_cap(rest)) if len(rest) == 1 else None
    if code is None:
        raise NothingWritten("key_not_on_this_keyboard")
    return code, flags


def _send(code, flags):
    graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    graphics.CGEventCreateKeyboardEvent.restype = c_void_p
    graphics.CGEventCreateKeyboardEvent.argtypes = [c_void_p, c_uint16, c_bool]
    graphics.CGEventSetFlags.argtypes = [c_void_p, c_uint64]
    graphics.CGEventPostToPid.argtypes = [c_int32, c_void_p]
    pid = int(subprocess.run(["pgrep", "-x", "Logic Pro"], capture_output=True,
                             text=True).stdout.split()[0])
    for down in (True, False):
        event = graphics.CGEventCreateKeyboardEvent(None, code, down)
        # Released without modifiers, or Logic goes on as if they were held.
        graphics.CGEventSetFlags(event, flags if down else flags & 0xA00000)
        graphics.CGEventPostToPid(pid, event)
        time.sleep(0.01)


def _stored():
    """{number: entry} of the assignment Logic uses now, asked from the preferences service."""
    core = live._cf
    core.CFPreferencesAppSynchronize.argtypes = [c_void_p]
    core.CFPreferencesCopyAppValue.restype = c_void_p
    core.CFPreferencesCopyAppValue.argtypes = [c_void_p, c_void_p]
    core.CFPropertyListCreateData.restype = c_void_p
    core.CFPropertyListCreateData.argtypes = [c_void_p, c_void_p, c_long, ctypes.c_ulong, c_void_p]
    for name in ("CFDataGetBytePtr", "CFDataGetLength"):
        getattr(core, name).argtypes = [c_void_p]
    core.CFDataGetBytePtr.restype, core.CFDataGetLength.restype = c_void_p, c_long
    domain = _string("com.apple.logic10")
    core.CFPreferencesAppSynchronize(domain)
    value = core.CFPreferencesCopyAppValue(_string("KeyCommands"), domain)
    data = value and core.CFPropertyListCreateData(None, value, 200, 0, None)  # 200: binary
    if not data:
        raise NothingWritten("key_commands_unreadable")
    raw = ctypes.string_at(core.CFDataGetBytePtr(data), core.CFDataGetLength(data))
    return {int(number): entry for number, entry in plistlib.loads(raw).items()}


def _key(entry, layout):
    """(key code, flags) of a stored entry. Flag 1: the entry names the key's position."""
    flags = sum(bit for mark, bit in STORED.items() if entry["Modifier"] & mark)
    if entry["Flags"] & 1:
        code = entry["Key"]
        return code, flags | (0x200000 if code in PAD else 0)
    char = entry["CharCode"] or entry["Key"]
    if char in CHARS:
        code, extra = SPECIAL[CHARS[char]], CHARS[char]
        return code, flags | (0xA00000 if extra in "←→↑↓" else 0x800000 if extra in "⌦⇞⇟⤒⤓" else 0)
    code = layout.get(_cap(chr(char)))
    if code is None:
        raise NothingWritten("key_not_on_this_keyboard")
    return code, flags


def _shown(entry):
    """The key for people. A code from 128 on exists on no keyboard, only programs send it."""
    marks = "".join(sign for sign, bit in MODIFIERS.items()
                    if any(b == bit and entry["Modifier"] & m for m, b in STORED.items()))
    if entry["Flags"] & 1:
        return "program key" if entry["Key"] >= PROGRAM else f"{marks}[{entry['Key']}]"
    char = entry["CharCode"] or entry["Key"]
    return marks + (CHARS.get(char) or _cap(chr(char)))


@lru_cache(maxsize=1)
def _build():
    with open("/Applications/Logic Pro.app/Contents/Info.plist", "rb") as file:
        return plistlib.load(file)["CFBundleVersion"]


def catalogue():
    """Every command with area, shown key, key to send and what stands in the way."""
    if _build() != names.BUILD:
        raise NothingWritten("commands_unknown_for_this_logic_version")
    layout, stored, rows = _layout(), _stored(), []
    count = Counter(names.COMMANDS.values())
    listed = [(number, *pair) for number, pair in names.COMMANDS.items()]
    listed += [(number, area, command) for area, command, number in names.ALSO]
    for number, area, command in listed:
        entry = stored.get(number)
        title = command if count[area, command] == 1 else f"{command} [{number}]"
        row = {"number": number, "area": names.AREAS[area], "command": title, "key": None,
               "send": None, "blocked_by": None if entry else "no_key_assigned"}
        if entry:
            row["key"] = _shown(entry)
            try:
                row["send"] = _key(entry, layout)
            except NothingWritten as error:
                row["blocked_by"] = str(error)
        rows.append(row)
    for area, command, key in names.FIXED:
        rows.append({"number": None, "area": names.AREAS[area], "command": command, "key": key,
                     "send": parse(key, layout), "blocked_by": None})
    for row in rows:
        if row["area"] not in AREAS:
            row["blocked_by"] = "area_not_supported"
    return rows


def search(text):
    """Commands whose name holds all words, with area, key and what stands in the way."""
    wanted = _plain(text).casefold()
    if len(wanted) < 2:
        raise NothingWritten("search_text_too_short")
    live._load()
    found = [row for row in catalogue()
             if all(word in row["command"].casefold() for word in wanted.split())]
    found.sort(key=lambda r: (r["command"].casefold() != wanted,
                              not r["command"].casefold().startswith(wanted)))
    return {"commands": [{**{k: row[k] for k in ("area", "command", "key", "blocked_by")},
                          "risky": bool(RISKY.search(row["command"]))} for row in found[:MOST]],
            "complete": len(found) <= MOST}


def _active(app):
    """The areas that take keys now, by the element with the focus; None if unknown."""
    element = attr(app, "AXFocusedUIElement")
    if element is not None and attr(element, "AXRole") in ("AXTextField", "AXTextArea"):
        raise NothingWritten("text_field_active")
    for _ in range(6):
        if element is None:
            return None
        name = label(element)
        if re.match(r"(Spur \d+ |Spuren enthält)", name):
            name = "Spuren"
        if name in ACTIVE and attr(element, "AXRole") == "AXGroup":
            return ACTIVE[name]
        element = attr(element, "AXParent")
    return None


def _ready(app, program):
    """The active areas, once nothing is in the way. Floating windows such as musical typing
    turn letters into notes, but leave a code alone that exists on no keyboard."""
    for _ in range(6):  # Logic shows nameless helper windows for a moment
        others = [w for w in attr(app, "AXWindows") or []
                  if attr(w, "AXSubrole") != "AXStandardWindow"]
        if all(program and attr(w, "AXTitle") and not attr(w, "AXModal") for w in others):
            return _active(app)
        time.sleep(0.1)
    raise NothingWritten("another_window_is_open")


def _focus(app, window, area):
    """Give an open panel that takes this area's keys the focus. Returns the active areas."""
    true = c_void_p.in_dll(live._cf, "kCFBooleanTrue")
    for element in walk(window, limit=4):
        name = label(element) if attr(element, "AXRole") == "AXGroup" else None
        if name in ACTIVE and area in ACTIVE[name]:
            live._ax.AXUIElementSetAttributeValue(element, _string("AXFocused"), true)
            for _ in range(5):
                areas = _active(app)
                if areas and area in areas:
                    return areas
                time.sleep(0.03)
    return None


def snapshot(app, project):
    """What a command can visibly change, cheap to read: windows, focus, the name of the last
    undo step and every value of the project window down to its panels."""
    _, window = live.project_window(app, project)
    focus = attr(app, "AXFocusedUIElement")
    state = {"windows": sorted((attr(w, "AXTitle") or "") + "/" + (attr(w, "AXSubrole") or "")
                               for w in attr(app, "AXWindows") or []),
             "focus": label(focus) if focus is not None else None}
    for menu in kids(attr(app, "AXMenuBar")):
        if attr(menu, "AXTitle") == "Bearbeiten":
            state["undo"] = next((attr(i, "AXTitle") for m in kids(menu) for i in kids(m)), None)
    seen = Counter()
    for element in walk(window, limit=8):
        role = attr(element, "AXRole")
        if role == "AXLayoutItem" and live.HEADER.fullmatch(label(element)):
            state["track:" + label(element)] = bool(attr(element, "AXFocused"))
        elif role in VALUES:
            # The hint behind the name shows the key and follows the modifiers held.
            name = f"{role[2:]}:{re.split(HINT, label(element))[0]}"
            seen[name] += 1
            value = attr(element, "AXValue")
            if isinstance(value, (str, int, float, bool)):
                state[f"{name}:{seen[name]}"] = value
    return state


def changes(before, after, most=12):
    """What differs, short: list entries added and removed, then single values."""
    found, single = {}, []
    for key in sorted(set(before) | set(after)):
        old, new = before.get(key), after.get(key)
        if old == new:
            continue
        if isinstance(old, list) and isinstance(new, list):
            found[key] = {"removed": [x for x in old if x not in new][:most],
                          "added": [x for x in new if x not in old][:most]}
        elif old is None or new is None:  # a panel with many switches was shown or hidden
            single.append(key)
        else:
            found[key] = {"before": old, "after": new}
    if len(single) > most:
        found["appeared_or_gone"] = len(single)
    else:
        found.update({k: {"before": before.get(k), "after": after.get(k)} for k in single})
    return found


def run_command(project, area, command, risky, started=lambda: None):
    """Send the key of exactly this command. `started` is called right before the key."""
    _prepare()
    app, command = live.logic(), _plain(command)
    _, window = live.project_window(app, project)
    if bool(RISKY.search(command)) != risky:
        raise NothingWritten("not_a_risky_command" if risky else "use_run_risky_command")
    rows = catalogue()
    found = [r for r in rows if r["area"] == area and r["command"] == command]
    if len(found) != 1:
        raise NothingWritten("command_not_found")
    row = found[0]
    if row["blocked_by"]:
        raise NothingWritten(row["blocked_by"])
    if area != GLOBAL:  # only the global commands work while another app is in front
        logic_tracks._in_front(app)
    areas = _ready(app, row["number"] is not None and row["send"][0] >= PROGRAM)
    if area not in (areas or ()):
        areas = _focus(app, window, area)
        if areas is None:
            opener = OPEN.get(area)
            raise NothingWritten("area_not_active" + (f": run {opener}" if opener else ""))
    others = [r["command"] for r in rows if r["send"] == row["send"]
              and r["number"] != row["number"] and r["area"] in areas]
    if others:
        raise NothingWritten("key_also_used_by: " + ", ".join(others)[:55])
    before, moving = snapshot(app, project), set()
    if before.get("CheckBox:Wiedergabe:1"):  # leave out what moves by itself
        time.sleep(0.1)
        again = snapshot(app, project)
        moving = {k for k in {*before, *again} if before.get(k) != again.get(k)}
    started()
    _send(*row["send"])
    changed, end = {}, time.monotonic() + WAIT
    while not changed and time.monotonic() < end:
        time.sleep(0.03)
        try:
            after = snapshot(app, project)
            changed = changes({k: v for k, v in before.items() if k not in moving},
                              {k: v for k, v in after.items() if k not in moving})
        except LogicError as error:  # the command may have closed or covered the project
            changed = {"project": {"before": project, "after": str(error)}}
    return {"area": area, "command": command, "key": row["key"], "sent": True,
            "reached": bool(changed), "changed": changed}


OPERATIONS = {
    "search_commands": (False, ("text",)),
    "run_command": (True, ("project", "area", "command")),
    "run_risky_command": (True, ("project", "area", "command")),
}


def run(route, values):
    begun = time.perf_counter()
    spec = OPERATIONS.get(route.get("operation"))
    if route.get("adapter") != ADAPTER or not spec or set(route["params"]) != set(spec[1]):
        raise Blocked("not a Logic key command route")
    found, error, sent = None, None, []
    try:
        wanted = {name: values[name] for name in spec[1]}
        if not spec[0]:
            found = search(wanted["text"])
        else:
            found = run_command(wanted["project"], wanted["area"], wanted["command"],
                                route["operation"] == "run_risky_command",
                                lambda: sent.append(True))
            if not found["reached"]:
                error = "sent_not_confirmed"
    except (LogicError, KeyError, ValueError, TypeError, OSError, StopIteration) as exc:
        if sent:
            raise Uncertain(str(exc)[:80]) from None
        error = str(exc)[:80]
    return {"accepted": error is None, "value": found, "error": error,
            "metrics": {"ms": (time.perf_counter() - begun) * 1000}}
