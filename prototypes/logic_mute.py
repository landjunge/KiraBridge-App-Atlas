"""Logic mute recovery candidate. No registered adapter, card, CLI or evidence writer.

The released Logic driver is a single fingerprinted unit. This prototype exercises
the recovered readback separately until a new driver can be verified natively.
"""

import time

from appatlas import logic_live as live
from appatlas import logic_tracks as tracks
from appatlas import logic_write as writer
from appatlas.logic_adapter import Uncertain


def _button(parent, labels):
    buttons = [child for child in live.kids(parent) if live.label(child) in labels]
    return buttons[0] if len(buttons) == 1 else None


def _header_mute(headers, names, number, name):
    """Match both directions. A repeated name or position is not a track identity."""
    if (not isinstance(name, str) or not name.strip() or not 1 <= number <= len(names)
            or names[number - 1] != name or names.count(name) != 1):
        return None
    matches = [row for row in headers if row[0] == number or row[1] == name]
    if len(matches) != 1 or matches[0][:2] != (number, name):
        return None
    button = _button(matches[0][2], {"Mute"} | live.MUTE)
    if button is None:
        return None
    # AX can return a number or a localized string. Never coerce unknown text to True.
    value = live.attr(button, "AXValue")
    if value in (0, "0", "aus", "off"):
        return False
    if value in (1, "1", "ein", "an", "on"):
        return True
    return None


def _strips(app, project):
    current, window = live.project_window(app, project)
    if current != project:
        raise live.LogicError("mute_project_unconfirmed")
    areas = [e for e in live.walk(window) if live.attr(e, "AXRole") == "AXLayoutArea"
             and live.label(e) == "Mixer" and len(live.kids(e)) > 2]
    if len(areas) != 1:
        raise live.LogicError("mute_mixer_unconfirmed")
    return [e for e in live.kids(areas[0]) if live.attr(e, "AXRole") == "AXLayoutItem"]


def mixer(project):
    """Read the mixer as usual. Only a matching visible header can confirm mute."""
    state = live.mixer(project)
    names = [s["name"] for s in state["strips"]]
    app = live.logic()
    try:
        headers = tracks._headers(app, state["project"])
    except live.LogicError as exc:
        if str(exc) != "track_list_not_visible":
            raise
        headers = []
    state["dialogs"] = state["dialogs"] or live.blocking(app)
    if state["dialogs"] or [live.label(s) for s in _strips(app, state["project"])] != names:
        headers = []
    for number, strip in enumerate(state["strips"], 1):
        if "mute" in strip:
            strip["mute"] = _header_mute(headers, names, number, strip["name"])
    return state


def _target(app, project, number, name):
    """Reacquire both the strip and its header for every observation."""
    if live.blocking(app):
        raise live.LogicError("mute_project_unconfirmed")
    strips = _strips(app, project)
    names = [live.label(e) for e in strips]
    mute = _header_mute(tracks._headers(app, project), names, number, name)
    if mute is None:
        raise live.LogicError("mute_header_unconfirmed")
    button = _button(strips[number - 1], live.MUTE)
    if button is None or live.attr(button, "AXEnabled") is not True or live.blocking(app):
        raise live.LogicError("mute_button_unconfirmed")
    return mute, button


def set_mute(project, number, name, value, *, apply=False):
    """Preview by default. Change once at most, then read the track header again."""
    if (not isinstance(project, str) or not project.strip() or type(number) is not int
            or number < 1 or not isinstance(name, str) or not name.strip()
            or type(value) is not int or value not in (0, 1) or type(apply) is not bool):
        raise writer.NothingWritten("invalid_mute_request")
    writer._prepare()
    app = live.logic()
    bound, _ = live.project_window(app, project)
    before, button = _target(app, bound, number, name)
    wanted = bool(value)
    result = {"strip": number, "name": name, "control": "mute", "before": before,
              "wanted": wanted, "applied": apply}
    if not apply:
        return result
    pressed = before != wanted
    try:
        if pressed:
            writer._press(button)
            time.sleep(0.3)
        after, _ = _target(app, bound, number, name)
    except (live.LogicError, OSError) as exc:
        if pressed:
            raise Uncertain("mute_readback_unconfirmed") from exc
        raise
    return {**result, "after": after, "reached": after == wanted}
