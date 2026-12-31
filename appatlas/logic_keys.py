"""The adapter routes `macos.logic.keys`: Logic's own key commands, by name.

Logic's key command window lists every command with the area it works in and the key the
user has given it. Nothing is hard-wired here: a changed key is simply read again.

A pressed key proves nothing. After sending, the project window is compared with how it was;
without a visible change the answer is "sent_not_confirmed". Observe then, do not repeat.
"""

import ctypes
import re
import subprocess
import time
from ctypes import c_bool, c_int32, c_long, c_uint8, c_uint16, c_uint32, c_uint64, c_void_p
from pathlib import Path

from . import logic_live as live
from . import logic_adapter, logic_render, logic_tracks
from .jxa import Blocked
from .logic_live import LogicError, attr, kids, label, walk
from .logic_timeline import _listing, _region
from .logic_write import NothingWritten, _prepare, _press, _string
from .schema import digest

ADAPTER = "macos.logic.keys"
Uncertain = logic_adapter.Uncertain
TITLE = "Tastaturkurzbefehlzuweisungen"
MOST = 50
GLOBAL = "Globale Befehle"
# Part of the main window with the focus: the areas whose commands take keys there.
# Other editors are not driven.
ACTIVE = {
    "Spuren": (GLOBAL, "Spuren im Hauptfenster", "Spuren und Editoren im Hauptfenster",
               "Verschiedene Fenster", "Anzeigen, die die Zeitskala anzeigen",
               "Anzeigen, die Automation anzeigen", "Fenster, die Audiodateien anzeigen"),
    "Mixer": (GLOBAL, "Mixer", "Verschiedene Fenster"),
}
AREAS = {area for areas in ACTIVE.values() for area in areas}
# Deleting, recording, replacing, undoing, closing: only through run_risky_command.
RISKY = re.compile(
    r"lösch|entfern|verwerf|zurücksetz|aufnahme|aufnehm|widerruf|wiederhol|ausschneid|"
    r"herausschneid|ersetz|überschreib|beenden|schließen|leeren|bereinig|konvertier|"
    r"normalis|zusammenf|reduzier|trimm|destruktiv|initialis|zurück zur gesicherten|"
    r"zur letzten gesicherten|einsetzen|aufräumen|alle spuren|aller spuren", re.I)
MODIFIERS = {"⌃": 0x40000, "⌥": 0x80000, "⇧": 0x20000, "⌘": 0x100000}
SPECIAL = {"˽": 49, "↩": 36, "⇥": 48, "⌫": 51, "⌦": 117, "←": 123, "→": 124, "↓": 125,
           "↑": 126, "⇞": 116, "⇟": 121, "⤒": 115, "⤓": 119}
KEYPAD = "0123456789+-*/=⌅"  # the window shows keypad and main keys alike


def fingerprint():
    """This file and everything of the live adapter it is built on."""
    data = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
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
        graphics.CGEventSetFlags(event, flags)
        graphics.CGEventPostToPid(pid, event)
        time.sleep(0.08)


class _Window:
    """Logic's key command window, open for the time of the block."""

    def __init__(self, app):
        self.app = app

    def _find(self):
        return next((w for w in attr(self.app, "AXWindows") or []
                     if (attr(w, "AXTitle") or "").startswith(TITLE)), None)

    def _opener(self):
        """The key Logic's menu shows for this window; pressing the nested entry does nothing."""
        for menu in kids(attr(self.app, "AXMenuBar"))[1:2]:
            for entry in (i for m in kids(menu) for i in kids(m)):
                if attr(entry, "AXTitle") == "Tastaturkurzbefehle":
                    for item in (i for m in kids(entry) for i in kids(m)):
                        char = attr(item, "AXMenuItemCmdChar")
                        if "uweisung" in (attr(item, "AXTitle") or "") and char:
                            mods = int(attr(item, "AXMenuItemCmdModifiers") or 0)
                            flags = (0x20000 if mods & 1 else 0) | (0x80000 if mods & 2 else 0) \
                                | (0x40000 if mods & 4 else 0) | (0 if mods & 8 else 0x100000)
                            return _layout().get(char.upper()), flags
        return None, 0

    def __enter__(self):
        if self._find() is not None:  # it may be learning a key, and the user is at work there
            raise NothingWritten("key_command_window_already_open")
        code, flags = self._opener()
        if code is None:
            raise NothingWritten("key_command_window_has_no_key")
        logic_tracks._in_front(self.app)
        _send(code, flags)
        for _ in range(40):
            time.sleep(0.15)
            self.window = self._find()
            if self.window is not None:
                break
        else:
            raise NothingWritten("key_command_window_did_not_open")
        try:
            time.sleep(0.3)
            parts = list(logic_render._parts(self.window, 8))
            self.field = next(e for e in parts if attr(e, "AXRole") == "AXTextField"
                              and any(label(c) == "Suchen" for c in kids(e)))
            self.list = next(e for e in parts if attr(e, "AXRole") == "AXOutline")
            self.shared = next(e for e in parts if label(e) == "Mehrfach verwendet")
        except StopIteration:
            self.__exit__()
            raise NothingWritten("key_command_window_unknown") from None
        return self

    def __exit__(self, *_):
        self._query("")
        for button in kids(self.window):
            if attr(button, "AXSubrole") == "AXCloseButton":
                _press(button)
        for _ in range(20):
            time.sleep(0.15)
            if self._find() is None:
                return

    def _query(self, text):
        field = getattr(self, "field", None)
        if field is None:
            return
        live._ax.AXUIElementSetAttributeValue(field, _string("AXValue"), _string(text))
        live._ax.AXUIElementPerformAction(field, _string("AXConfirm"))
        time.sleep(0.4)

    def _rows(self, most=None):
        area, found = None, []
        for row in kids(self.list):
            if attr(row, "AXRole") != "AXRow":
                continue
            cells = kids(row)
            texts = [next((attr(e, "AXValue") for e in kids(c)
                           if attr(e, "AXRole") == "AXStaticText"), "") for c in cells[:2]]
            if len(cells) == 1:
                area = texts[0].replace("\xa0", " ")
                continue
            if most is not None and len(found) >= most:
                return found, False
            found.append({"area": area, "command": _plain(texts[0]), "key": texts[1] or None})
        return found, True

    def search(self, text, most=None):
        self._query(text)
        return self._rows(most)

    def sharing(self, key):
        """(area, command) of all commands Logic lists as sharing this key with another."""
        self._query("")
        _press(self.shared)
        time.sleep(0.8)
        try:
            heading, found = None, []
            for row in kids(self.list):  # names are read for matching keys only: far fewer calls
                cells = kids(row)
                if len(cells) == 1:
                    heading = cells[0]
                elif len(cells) > 1 and key in [attr(e, "AXValue") for e in kids(cells[1])[2:]]:
                    found.append((attr(kids(heading)[0], "AXValue").replace("\xa0", " "),
                                  _plain(attr(kids(cells[0])[0], "AXValue"))))
            return found
        finally:
            _press(self.shared)
            time.sleep(0.3)


def _why_not(row, layout):
    """Why this command cannot be run here, or None."""
    if row["area"] not in AREAS:
        return "area_not_supported"
    if not row["key"]:
        return "no_key_assigned"
    try:
        parse(row["key"], layout)
    except NothingWritten as error:
        return str(error)
    return None


def search(text):
    """Commands whose name holds the text, with area, current key and what stands in the way."""
    if len(_plain(text)) < 2:
        raise NothingWritten("search_text_too_short")
    _prepare()
    app, layout = live.logic(), _layout()
    if logic_render._windows(app):
        raise NothingWritten("another_dialog_is_open")
    with _Window(app) as window:
        rows, complete = window.search(_plain(text), MOST)
    for row in rows:
        row.update(risky=bool(RISKY.search(row["command"])), blocked_by=_why_not(row, layout))
    return {"commands": rows, "complete": complete}


def _active(app):
    """The areas that take keys now, by the element with the focus."""
    element = attr(app, "AXFocusedUIElement")
    if element is None:
        raise NothingWritten("active_area_unknown")
    name = label(element)
    if re.match(r"(Spur \d+ |Spuren enthält)", name) or _region(element):
        name = "Spuren"
    elif attr(element, "AXRole") != "AXGroup":  # a text field called "Spuren" is no area
        name = None
    if name not in ACTIVE:
        raise NothingWritten("active_area_unknown")
    return ACTIVE[name]


def _ready(app, area):
    """The areas taking keys, if this one is among them and nothing else catches the key.
    Musical typing and step input are floating windows that turn letters into notes."""
    logic_tracks._in_front(app)
    if live.blocking(app):
        raise NothingWritten("another_window_is_open")
    areas = _active(app)
    if area not in areas:
        raise NothingWritten("area_not_supported" if area not in AREAS else "area_not_active")
    return areas


def snapshot(app, project):
    """What a command can visibly change in the project window."""
    _, window = live.project_window(app, project)
    moving = live.transport(project)
    state = {"windows": sorted((attr(w, "AXTitle") or "") + "/" + (attr(w, "AXSubrole") or "")
                               for w in attr(app, "AXWindows") or [])}
    for key in ("tempo", "time_signature", "cycle", "recording", "playing"):
        state[key] = moving.get(key)
    if not moving.get("playing"):  # the playhead moves by itself while playing
        state["playhead"] = (moving.get("bar"), moving.get("beat"))
    seen = {}
    for element in walk(window, limit=5):
        if attr(element, "AXRole") in ("AXCheckBox", "AXRadioButton"):
            name = label(element)
            seen[name] = seen.get(name, -1) + 1
            state[f"switch:{name}:{seen[name]}"] = bool(attr(element, "AXValue"))
    state["tracks"] = [{k: t[k] for k in sorted(t)} for t in live.tracks(project)["tracks"]]
    try:
        state["regions"] = [{k: v for k, v in r.items() if k != "_element"}
                            for r in _listing(app, project)]
    except NothingWritten:
        state["regions"] = None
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


def _pick(rows, area, command):
    found = [r for r in rows if r["area"] == area and r["command"] == _plain(command)]
    if len(found) != 1:
        raise NothingWritten("command_ambiguous" if found else "command_not_found")
    return found[0]


def run_command(project, area, command, risky, started=lambda: None):
    """Press the key of exactly this command. `started` is called right before the key."""
    _prepare()
    app, layout = live.logic(), _layout()
    live.project_window(app, project)
    if bool(RISKY.search(_plain(command))) != risky:
        raise NothingWritten("not_a_risky_command" if risky else "use_run_risky_command")
    areas = _ready(app, area)
    with _Window(app) as window:
        row = _pick(window.search(_plain(command))[0], area, command)
        if reason := _why_not(row, layout):
            raise NothingWritten(reason)
        others = [c for a, c in window.sharing(row["key"])
                  if a in areas and (a, c) != (area, row["command"])]
    if others:
        raise NothingWritten("key_also_used_by: " + ", ".join(others)[:55])
    if _ready(app, area) != areas:
        raise NothingWritten("active_area_changed")
    before = snapshot(app, project)
    started()
    _send(*parse(row["key"], layout))
    changed = {}
    for _ in range(6):
        time.sleep(0.5)
        try:
            changed = changes(before, snapshot(app, project))
        except LogicError as error:  # the command may have closed or covered the project
            changed = {"project": {"before": project, "after": str(error)}}
        if changed:
            break
    return {**row, "sent": True, "reached": bool(changed), "changed": changed}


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
