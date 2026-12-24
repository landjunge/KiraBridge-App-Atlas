"""Effect slots and plug-in settings: insert at a position, replace, move, presets.

Logic offers no menu entry to move a plug-in. A move copies the plug-in's setting,
inserts the same plug-in at the target, pastes, compares every parameter the Controls
view shows and only then removes the original. Automation and anything Logic does not
put into a setting stays behind with the original.
"""

import threading
import time

from . import logic_live as live
from .logic_live import attr, kids, label, walk
from .logic_write import (NothingWritten, _append_slot, _entry, _find_strip, _open, _plugin_window, _popup,
                          _prepare, _press, _string, close_windows, effect, rows, strip)


def _close_menus(app):
    for popup in list(_popup(app)):
        live._ax.AXUIElementPerformAction(popup, _string("AXCancel"))
    time.sleep(0.5)


def _state(app, project, number, name):
    return live._strip(_find_strip(app, project, number, name), True)


def _chain(app, project, number, name):
    return [s["plugin"] for s in _state(app, project, number, name)["inserts"]]


def _slot(state, slot, plugin):
    found = [s for s in state["inserts"] if s["slot"] == int(slot)]
    if not found:
        raise NothingWritten("slot_unknown")
    if found[0]["plugin"] != plugin:
        raise NothingWritten("slot_holds_other_plugin")
    return found[0]


def _insert_button(target, state, position):
    """The mark above an occupied slot inserts before it; behind the last: an empty slot."""
    if position == len(state["inserts"]) + 1:
        return _append_slot(target)
    plugin = state["inserts"][position - 1]["_element"]
    height = live.top(plugin)
    above = [c for c in kids(target) if label(c) == "Takt einfügen" and height is not None
             and live.top(c) is not None and 0 <= height - live.top(c) <= 3]
    if len(above) != 1:
        raise NothingWritten("insert_mark_not_found")
    return above[0]


def _choose(app, button, path):
    item = _entry(app, _open(app, button), path)
    # Loading a plug-in opens its window and only then returns.
    threading.Thread(target=_press, args=(item,), daemon=True).start()


def _await_chain(app, project, number, name, wanted):
    chain = None
    for _ in range(30):
        time.sleep(0.4)
        try:  # Logic may show no window at all while a plug-in loads
            chain = _chain(app, project, number, name)
        except live.LogicError:
            continue
        if chain == wanted:
            break
    return chain


def insert_at(number, name, path, position, apply=False, project=None):
    """path: menu path "Delay/Tape Delay"; position: slot the new plug-in gets."""
    _prepare()
    app = live.logic()
    target = _find_strip(app, project, number, name)
    state = live._strip(target, True)
    before = [s["plugin"] for s in state["inserts"]]
    position = int(position)
    if not 1 <= position <= len(before) + 1:
        raise NothingWritten("position_out_of_range")
    button = _insert_button(target, state, position)
    new = str(path).split("/")
    result = {"strip": number, "name": name, "before": before, "applied": bool(apply)}
    if not apply:
        return result
    _choose(app, button, new)
    wanted = before[:position - 1] + [new[-1]] + before[position - 1:]
    after = _await_chain(app, project, number, name, wanted)
    result.update(after=after, reached=after == wanted)
    return result


def replace(number, name, slot, plugin, path, apply=False, project=None):
    _prepare()
    app = live.logic()
    state = _state(app, project, number, name)
    before = [s["plugin"] for s in state["inserts"]]
    element = _slot(state, slot, plugin)["_element"]
    new = str(path).split("/")
    result = {"strip": number, "name": name, "before": before, "applied": bool(apply)}
    if not apply:
        return result
    _choose(app, live._child(element, {"Liste"}), new)
    wanted = before[:int(slot) - 1] + [new[-1]] + before[int(slot):]
    after = _await_chain(app, project, number, name, wanted)
    result.update(after=after, reached=after == wanted)
    return result


def _controls(app, window):
    views = [c for c in kids(window) if attr(c, "AXRole") == "AXMenuButton"]
    if views and attr(views[0], "AXTitle") != "Regler":
        menu = _open(app, views[0])
        _press(_entry(app, menu, ("Regler",)))
        time.sleep(1.5)


def _open_slot(app, state, slot, plugin, name):
    close_windows()
    element = _slot(state, slot, plugin)["_element"]
    opens = [c for c in kids(element) if attr(c, "AXRole") == "AXButton" and label(c) != "Liste"]
    if len(opens) != 1:
        raise live.LogicError("slot_has_no_open_button")
    threading.Thread(target=_press, args=(opens[0],), daemon=True).start()
    for _ in range(30):
        time.sleep(0.4)
        try:
            window = _plugin_window(app, name, plugin)
        except live.LogicError:
            continue
        _controls(app, window)
        return _plugin_window(app, name, plugin)
    raise live.LogicError("plugin_window_not_open")


def open_effect(number, name, slot, plugin, apply=False, project=None):
    """Open one effect's window in Controls view, for parameters and presets."""
    _prepare()
    app = live.logic()
    state = _state(app, project, number, name)
    _slot(state, slot, plugin)
    result = {"strip": number, "name": name, "plugin": plugin, "applied": bool(apply)}
    if not apply:
        return result
    window = _open_slot(app, state, slot, plugin, name)
    result.update(reached=True,
                  controls_view=any(attr(e, "AXRole") == "AXRow" for e in walk(window)))
    return result


def _setting_button(window, plugin):
    """The pop-up in front of the plug-in's name in the window head."""
    popups = []
    for child in kids(window):
        role = attr(child, "AXRole")
        if role == "AXPopUpButton":
            popups.append(child)
        elif role == "AXStaticText" and attr(child, "AXValue") == plugin and popups:
            return popups[-1]
    raise NothingWritten("setting_menu_not_found")


COMMANDS = {"Setting", "Widerrufen", "Wiederholen", "Weiter", "Zurück", "Kopieren", "Einsetzen",
            "Laden …", "Sichern", "Sichern unter …", "Kopie sichern unter …",
            "Als Standard sichern", "Standard aufrufen", "Löschen",
            "Plug-in-Undo-Schritte in Projekt-Undo-Verlauf einbeziehen"}


def presets(title, plugin):
    """Preset names as "folder/name", from the menu of the open window."""
    _prepare()
    app = live.logic()
    button = _setting_button(_plugin_window(app, title, plugin), plugin)
    menu = _open(app, button)
    found = []

    def collect(menu, prefix, depth):
        for item in kids(menu):
            text = attr(item, "AXTitle")
            if not text or (not prefix and text in COMMANDS):
                continue
            below = [c for c in kids(item) if attr(c, "AXRole") == "AXMenu"]
            if not below:
                found.append(prefix + text)
            elif depth < 3:
                if not kids(below[0]):
                    _press(item)
                    time.sleep(0.4)
                collect(below[0], f"{prefix}{text}/", depth + 1)

    collect(menu, "", 0)
    _close_menus(app)
    return {"window": title, "plugin": plugin, "current": attr(button, "AXValue"),
            "presets": found}


def load_preset(title, plugin, preset, apply=False):
    _prepare()
    app = live.logic()
    window = _plugin_window(app, title, plugin)
    button = _setting_button(window, plugin)
    path = str(preset).split("/")
    if path[0] in COMMANDS:
        raise NothingWritten("not_a_preset")
    result = {"window": title, "plugin": plugin, "before": attr(button, "AXValue"),
              "applied": bool(apply)}
    item = _entry(app, _open(app, button), path)
    if not apply:
        _close_menus(app)
        return result
    _press(item)
    for _ in range(20):
        time.sleep(0.4)
        shown = attr(_setting_button(_plugin_window(app, title, plugin), plugin), "AXValue")
        if shown == path[-1]:
            break
    result.update(after=shown, reached=shown == path[-1])
    return result


def _values(window):
    return {entry["id"]: entry.get("raw") for entry, _ in rows(window)}


def _command(app, window, plugin, text):
    menu = _open(app, _setting_button(window, plugin))
    _press(_entry(app, menu, (text,)))
    time.sleep(1.5)


def _sidechain(window):
    children = kids(window)
    for index, child in enumerate(children):
        if attr(child, "AXValue") == "Sidechain:" and index:
            return attr(children[index - 1], "AXValue")
    return None


def move(number, name, slot, plugin, to, apply=False, project=None):
    _prepare()
    app = live.logic()
    state = _state(app, project, number, name)
    before = [s["plugin"] for s in state["inserts"]]
    slot, to = int(slot), int(to)
    source = _slot(state, slot, plugin)
    if not 1 <= to <= len(before) or to == slot:
        raise NothingWritten("target_out_of_range")
    result = {"strip": number, "name": name, "before": before, "applied": bool(apply)}
    if not apply:
        return result
    window = _open_slot(app, state, slot, plugin, name)
    if _sidechain(window) not in (None, "Intern"):
        close_windows()
        raise NothingWritten("sidechain_would_be_lost")
    values = _values(window)
    if not values:
        close_windows()
        raise NothingWritten("settings_not_verifiable")
    _command(app, window, plugin, "Kopieren")
    close_windows()
    wanted = list(before)
    wanted.insert(to - 1, wanted.pop(slot - 1))
    position = to if to < slot else to + 1
    target = _find_strip(app, project, number, name)
    fresh = live._strip(target, True)
    # No category path is needed: the plug-in just in use heads the menu under "Benutzt".
    _choose(app, _insert_button(target, fresh, position), (plugin,))
    inserted = before[:position - 1] + [plugin] + before[position - 1:]
    if _await_chain(app, project, number, name, inserted) != inserted:
        raise live.LogicError("copy_not_inserted")
    copy = _open_slot(app, _state(app, project, number, name), position, plugin, name)
    _command(app, copy, plugin, "Einsetzen")
    carried = _values(_plugin_window(app, name, plugin))
    close_windows()
    if carried != values:
        different = sorted(k for k in values if carried.get(k) != values[k])
        result.update(after=_chain(app, project, number, name), reached=False,
                      different=different[:20], original_kept=True)
        return result
    old = slot if to > slot else slot + 1
    if source["bypassed"]:
        strip(number, name, f"bypass:{position}", 1, True, project, plugin)
    effect(number, name, "remove", old, True, project, plugin)
    after = _await_chain(app, project, number, name, wanted)
    result.update(after=after, reached=after == wanted, parameters_compared=len(values))
    return result
