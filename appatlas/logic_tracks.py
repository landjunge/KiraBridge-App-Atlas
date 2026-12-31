"""Add, rename and delete tracks of the open Logic project through its menus.

Routes as explored in docs/contracts/logic-control-routes-v1.json. A track is named by
number AND name; both must match. These calls bring Logic to the front and move the
track focus. Only visible track headers are seen (no hidden tracks, closed stacks).
"""

import ctypes
import time

from . import logic_live as live
from .logic_live import LogicError, attr, kids, label, walk
from .logic_write import NothingWritten, _prepare, _press, _string


def _true(element, name):
    value = ctypes.c_void_p.in_dll(live._cf, "kCFBooleanTrue")
    return live._ax.AXUIElementSetAttributeValue(element, _string(name), value) == 0


def _window(app, project):
    return live.project_window(app, project)[1]


def _group(window, name):
    for element in walk(window):
        if label(element) == name:
            return kids(element)
    raise LogicError("track_list_not_visible")


def _headers(app, project):
    found = []
    for header in _group(_window(app, project), "Spuren Titel"):
        match = live.HEADER.fullmatch(label(header))
        if match:
            found.append((int(match.group(1)), match.group(2), header))
    return found


def _names(app, project):
    return [name for _, name, _ in _headers(app, project)]


def _focus(app, project, number, name):
    headers = _headers(app, project)
    found = [h for n, t, h in headers if (n, t) == (number, name)]
    if len(found) != 1:
        raise NothingWritten("track_does_not_match")
    _true(app, "AXFrontmost")
    time.sleep(0.8)
    _true(_window(app, project), "AXMain")  # key commands go to the main window
    # Pressing "Hat Fokus" does nothing for a track that is not selected (12.2);
    # setting the selection of the header column does.
    group = next(e for e in walk(_window(app, project)) if label(e) == "Spuren Titel")
    live._cf.CFArrayCreate.restype = ctypes.c_void_p
    live._cf.CFArrayCreate.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p),
                                       ctypes.c_long, ctypes.c_void_p]
    def choose(header):
        selection = live._cf.CFArrayCreate(None, (ctypes.c_void_p * 1)(header), 1, None)
        live._ax.AXUIElementSetAttributeValue(group, _string("AXSelectedChildren"), selection)
        time.sleep(0.8)

    def selected_numbers():
        return [n for n, _, h in _headers(app, project) if attr(h, "AXSelected")]

    # With one track selected this replaces the selection; with several it only toggles
    # the given one, so the others are toggled off until the wanted track stands alone.
    if selected_numbers() != [number]:
        choose(found[0])
    for _ in range(len(headers)):
        chosen = selected_numbers()
        others = [n for n in chosen if n != number]
        if not others:
            if not chosen:
                choose(found[0])
            break
        choose(next(h for n, _, h in _headers(app, project) if n == others[0]))
    areas = _group(_window(app, project), "Spuren enthält")
    index = [n for n, _, _ in headers].index(number)
    if index < len(areas):
        _true(areas[index], "AXFocused")
    selected = [n for n, _, h in _headers(app, project) if attr(h, "AXSelected")]
    if selected != [number]:
        raise NothingWritten("track_not_focused")


# Characters at the same place on QWERTY and QWERTZ, as macOS key codes.
KEYS = {"S": 1, "D": 2, "F": 3, "H": 4, "G": 5, "X": 7, "C": 8, "V": 9, "B": 11, "E": 14,
        "R": 15, "T": 17, "O": 31, "U": 32, "I": 34, "P": 35, "L": 37, "J": 38, "K": 40, "N": 45, "W": 13,
        "1": 18, "2": 19, "3": 20, "4": 21, "5": 23, "6": 22, "7": 26, "8": 28, "9": 25}


def _shortcut(app, path):
    """(key code, event flags) Logic shows for this entry now, or None.

    Read from the closed menu each time, so the user's own assignment counts and is
    never changed. Only letters and digits with Command: other keys depend on the focused area,
    and the delete commands have none."""
    node = attr(app, "AXMenuBar")
    for position, name in enumerate(path):
        level = kids(node) if position == 0 else [i for m in kids(node) for i in kids(m)]
        found = [i for i in level if attr(i, "AXTitle") == name]
        if len(found) != 1:
            return None
        node = found[0]
    char, mods = attr(node, "AXMenuItemCmdChar"), attr(node, "AXMenuItemCmdModifiers")
    if char not in KEYS or mods is None or int(mods) & ~7:  # 8: without Command
        return None
    mods = int(mods)
    return KEYS[char], (0x100000 | (0x20000 if mods & 1 else 0)
                        | (0x80000 if mods & 2 else 0) | (0x40000 if mods & 4 else 0))


def _in_front(app):
    """A key sent while Logic is still coming to the front can get lost."""
    for _ in range(10):
        if attr(app, "AXFrontmost"):
            time.sleep(0.4)
            if attr(app, "AXFrontmost"):
                return
        _true(app, "AXFrontmost")
        time.sleep(0.4)
    raise NothingWritten("logic_not_in_front")


def _menu(app, path, done=None):
    """Run one menu bar entry, by its key command where Logic shows one.

    `done` tells whether the command took effect. Give it only where running the command
    twice does no harm: without an effect after five seconds the menu entry is pressed.
    Logic only updates enabled states while the menu is open."""
    keys = _shortcut(app, path)
    if keys:
        from .logic_automation import _key
        _in_front(app)
        _key(*keys)
        if done is None:
            time.sleep(1.5)
            return
        for _ in range(20):
            time.sleep(0.25)
            if done():
                return
    node = attr(app, "AXMenuBar")
    top = None
    for position, name in enumerate(path):
        items = kids(node) if position == 0 else kids(kids(node)[0])
        found = [i for i in items if attr(i, "AXTitle") == name]
        if not found:
            break
        node = found[0]
        top = top or node
        if position < len(path) - 1:
            _press(node)
            time.sleep(0.8)
    else:
        if attr(node, "AXEnabled"):
            _press(node)
            time.sleep(1.5)
            return
    for child in kids(top) if top else []:
        live._ax.AXUIElementPerformAction(child, _string("AXCancel"))
    raise NothingWritten("menu_entry_unavailable")


def add_track(project, apply=False):
    _prepare()
    app = live.logic()
    before = _names(app, project)
    result = {"before": before, "applied": bool(apply)}
    if not apply:
        return result
    _true(app, "AXFrontmost")
    time.sleep(0.8)
    areas = _group(_window(app, project), "Spuren enthält")
    _true(areas[-1], "AXFocused")
    _menu(app, ("Spur", "Neue Spur für Software-Instrument"))
    time.sleep(2)
    after = _names(app, project)
    added = next((i for i, name in enumerate(after)
                  if i >= len(before) or name != before[i]), None)
    result.update(after=after, reached=len(after) == len(before) + 1,
                  track=None if added is None else {"number": added + 1, "name": after[added]})
    return result


def rename_track(project, number, name, new_name, apply=False):
    _prepare()
    app = live.logic()
    headers = _headers(app, project)
    if [t for n, t, _ in headers if n == number] != [name]:
        raise NothingWritten("track_does_not_match")
    result = {"number": number, "before": name, "wanted": new_name, "applied": bool(apply)}
    if not apply:
        return result
    _focus(app, project, number, name)
    _menu(app, ("Spur", "Spur umbenennen"))
    field = attr(app, "AXFocusedUIElement")
    if field is None or attr(field, "AXRole") != "AXTextField" or attr(field, "AXValue") != name:
        raise LogicError("name_field_not_open")
    text = _string(new_name)
    live._ax.AXUIElementSetAttributeValue(field, _string("AXValue"), text)
    live._ax.AXUIElementPerformAction(field, _string("AXConfirm"))
    time.sleep(0.5)
    others = [h for n, _, h in _headers(app, project) if n != number]
    if others:  # Return alone did not close the field
        other = next((n, t) for n, t, _ in _headers(app, project) if n != number)
        _focus(app, project, *other)
    time.sleep(1)
    after = [t for n, t, _ in _headers(app, project) if n == number]
    result.update(after=after[0] if after else None, reached=after == [new_name])
    return result


def delete_track(project, number, name, apply=False):
    _prepare()
    app = live.logic()
    before = _names(app, project)
    if not 1 <= number <= len(before) or before[number - 1] != name:
        raise NothingWritten("track_does_not_match")
    result = {"number": number, "name": name, "before": before, "applied": bool(apply)}
    if not apply:
        return result
    _focus(app, project, number, name)
    _menu(app, ("Spur", "Spur löschen"))
    time.sleep(1.5)
    dialogs = live.blocking(app)
    after = _names(app, project)
    result.update(after=after, dialogs=dialogs,
                  reached=after == before[:number - 1] + before[number:])
    return result
