"""Export, bounce and the dialogs on the way, each proven by the file or track it leaves.

A file is written beside the project under the given name; an existing one is refused.
A dialog this module did not expect is left open and reported in `dialogs`.
"""

import ctypes
import struct
import time

from . import logic_live as live
from . import logic_tracks
from .logic_live import attr, kids, label, walk
from .logic_project import _open_window, _path
from .logic_tracks import _menu, _true
from .logic_write import NothingWritten, _prepare, _press, _string, _write

MIDI = ("Ablage", "Exportieren", "Alle MIDI-Spuren als MIDI-Datei …")
TRACK = ("Ablage", "Exportieren", "1 Spur als Audiodatei …")
MIX = ("Ablage", "Bouncen", "Projekt oder Abschnitt …")
IN_PLACE = ("Ablage", "Bouncen", "Spur an gleicher Stelle …")
NO_MIDI = "Keine Spuren oder Events gefunden!"
GONE, EMPTY = 20, 120  # half-second polls: file missing, file without any audio


def _is_plugin_window(window):
    return {"Link", "vergleichen"} <= {label(c) for c in kids(window)}


def _windows(app):
    """Everything in front of the project: dialog windows, panels and sheets."""
    found = []
    for window in attr(app, "AXWindows") or []:
        if attr(window, "AXSubrole") != "AXStandardWindow":
            found.append(window)
        found += [c for c in kids(window) if attr(c, "AXRole") == "AXSheet"]
    return [w for w in found if not _is_plugin_window(w) and _buttons(w)]


def _parts(element, limit=12):
    """Like walk, without the rows of file lists: a full folder takes minutes to read."""
    yield element
    if limit and attr(element, "AXRole") not in ("AXOutline", "AXTable", "AXBrowser", "AXList"):
        for child in kids(element):
            yield from _parts(child, limit - 1)


def _buttons(window):
    return {attr(e, "AXTitle"): e for e in _parts(window)
            if attr(e, "AXRole") == "AXButton" and attr(e, "AXTitle")}


def _identified(window):
    return {attr(e, "AXIdentifier"): e for e in _parts(window) if attr(e, "AXIdentifier")}


def _describe(window):
    texts = [attr(e, "AXValue") for e in _parts(window, 8)
             if attr(e, "AXRole") == "AXStaticText"]
    return {"title": attr(window, "AXTitle") or "",
            "texts": [t for t in texts if isinstance(t, str) and t.strip()][:30],
            "buttons": sorted(_buttons(window))[:20]}


def dialogs():
    """Every dialog, panel and sheet Logic shows, with its texts and buttons."""
    _prepare()
    app = live.logic()
    return {"dialogs": [_describe(w) for w in _windows(app)]}


def answer_dialog(title, button, apply=False):
    """Press one named button of the one dialog with this title."""
    _prepare()
    app = live.logic()
    found = [w for w in _windows(app) if (attr(w, "AXTitle") or "") == title]
    if len(found) != 1 or button not in _buttons(found[0]):
        raise NothingWritten("dialog_or_button_not_found")
    result = {"dialog": _describe(found[0]), "button": button, "applied": bool(apply)}
    if apply:
        _press(_buttons(found[0])[button])
        time.sleep(1.5)
        after = [_describe(w) for w in _windows(app)]
        result.update(after=after, reached=result["dialog"] not in after)
    return result


def _wait_window(app, test, seconds=20):
    for _ in range(int(seconds / 0.4)):
        for window in _windows(app):
            if test(window):
                return window
        time.sleep(0.4)
    return None


def _is_save_panel(window):
    return "saveAsNameTextField" in _identified(window)


def _front(app, project):
    for _ in range(20):  # a progress window after an import closes by itself
        if not _windows(app):
            break
        time.sleep(0.5)
    if _windows(app):
        raise NothingWritten("another_dialog_is_open")
    _true(app, "AXFrontmost")
    time.sleep(0.8)
    _true(_open_window(app, project), "AXMain")


def _target(app, project, name, suffix):
    path = _path(_open_window(app, project))
    if path is None or "/" in name or not name:
        raise NothingWritten("project_never_saved" if path is None else "name_invalid")
    stem = name[:-len(suffix)] if name.lower().endswith(suffix) else name
    target = path.parent / f"{stem}{suffix}"
    if target.exists():
        raise NothingWritten("target_exists")
    return target


def _type(app, code, flags=0):
    """One key to the file panel, which runs in its own process: only while Logic is in front."""
    if not attr(app, "AXFrontmost"):
        raise live.LogicError("logic_not_in_front")
    graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    graphics.CGEventCreateKeyboardEvent.restype = ctypes.c_void_p
    graphics.CGEventCreateKeyboardEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint16,
                                                    ctypes.c_bool]
    graphics.CGEventSetFlags.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
    graphics.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    for down in (True, False):
        event = graphics.CGEventCreateKeyboardEvent(None, code, down)
        graphics.CGEventSetFlags(event, flags)
        graphics.CGEventPost(0, event)
        time.sleep(0.05)


def _choose_folder(app, panel, folder):
    """Go to the folder by its full path (Shift-Command-G). The location popup only lists
    recent folders, and only by name."""
    _type(app, 5, 0x120000)
    field = None
    for _ in range(20):
        time.sleep(0.25)
        field = _identified(panel).get("PathTextField")
        if field is not None:
            break
    if field is None:
        return False
    live._ax.AXUIElementSetAttributeValue(field, _string("AXValue"), _string(str(folder)))
    time.sleep(0.8)
    if attr(field, "AXValue") != str(folder):
        _type(app, 53)
        time.sleep(0.8)
        return False
    _type(app, 36)
    for _ in range(20):
        time.sleep(0.25)
        parts = _identified(panel)
        if "PathTextField" not in parts:
            return attr(parts.get("where popup"), "AXValue") == folder.name
    return False


def _save_as(app, panel, target):
    """Name the file in the project's folder; the file itself is checked afterwards."""
    if not _choose_folder(app, panel, target.parent):
        _press(_identified(panel)["CancelButton"])
        raise NothingWritten("save_folder_is_elsewhere")
    parts = _identified(panel)
    field = parts["saveAsNameTextField"]
    live._ax.AXUIElementSetAttributeValue(field, _string("AXValue"), _string(target.name))
    time.sleep(0.5)
    if attr(field, "AXValue") != target.name:
        _press(parts["CancelButton"])
        raise NothingWritten("name_not_accepted")
    _press(_identified(panel)["OKButton"])


def _wait_file(app, target, seconds=1800):
    """Until the file stops growing, holds all the data its header announces and no
    progress window is left. A long export takes minutes and pauses on the way.

    Logic drops a failed export: it creates a file without audio and moves it to the
    Trash seconds later. A file that stays away, or stays empty, ends the wait."""
    size, still, seen, gone = -1, 0, False, 0
    for _ in range(int(seconds / 0.5)):
        time.sleep(0.5)
        now = target.stat().st_size if target.is_file() else -1
        still = still + 1 if now == size and now > 0 else 0
        size = now
        seen = seen or now >= 0
        gone = gone + 1 if seen and now < 0 else 0
        if gone >= GONE:
            return False
        if still >= 4 and not _windows(app):
            if target.suffix.lower() != ".wav":
                return True
            facts = _facts(target)
            if facts.get("complete"):
                return True
            if still >= EMPTY and facts.get("seconds") == 0:
                return False
    return False


def _midi_facts(path):
    data = path.read_bytes()
    if data[:4] != b"MThd":
        return {"valid": False}
    _, _, tracks, division = struct.unpack(">IHHH", data[4:14])
    return {"valid": True, "midi_tracks": tracks, "ticks_per_beat": division}


def _audio_facts(path):
    data = path.read_bytes()[:12]
    kind = "wave" if data[:4] == b"RIFF" else "aiff" if data[:4] == b"FORM" else "unknown"
    facts = {"valid": kind != "unknown", "format": kind}
    if kind == "wave":
        with path.open("rb") as handle:
            handle.seek(12)
            rate = None
            while True:
                head = handle.read(8)
                if len(head) < 8:
                    break
                name, length = head[:4], struct.unpack("<I", head[4:])[0]
                if name == b"fmt ":
                    chunk = handle.read(length)
                    rate = struct.unpack("<I", chunk[8:12])[0]
                    continue
                if name == b"data" and rate:
                    # Logic writes the header first, with the final length.
                    facts["seconds"] = round(length / rate, 2)
                    facts["complete"] = (length > 0
                                         and path.stat().st_size >= handle.tell() + length)
                    break
                handle.seek(length + (length & 1), 1)
    return facts


def _facts(target):
    """The audio facts, or an invalid result when Logic has taken the file away."""
    try:
        return _audio_facts(target)
    except FileNotFoundError:
        return {"valid": False, "missing": True}


def _result(app, target, done, facts):
    return {"target": str(target), "applied": True,
            "reached": done and facts["valid"] and facts.get("complete", True),
            "bytes": target.stat().st_size if target.is_file() else 0, "file": facts,
            "dialogs": [_describe(w) for w in _windows(app)]}


def export_midi(project, name, apply=False):
    _prepare()
    app = live.logic()
    target = _target(app, project, name, ".mid")
    if not apply:
        return {"target": str(target), "applied": False}
    _front(app, project)
    _menu(app, MIDI, lambda: _windows(app))
    panel = _wait_window(app, _is_save_panel)
    if panel is None:
        raise NothingWritten("save_dialog_did_not_open")
    _save_as(app, panel, target)
    if _nothing_to_export(app):  # Logic leaves a file without any track behind
        return {"target": str(target), "applied": True, "reached": False,
                "reason": "project_has_no_midi", "dialogs": dialogs()["dialogs"]}
    done = _wait_file(app, target, 60)
    return _result(app, target, done, _midi_facts(target) if target.is_file() else {"valid": False})


def _nothing_to_export(app):
    """Close Logic's notice that the project holds no MIDI; it appears right after saving."""
    for _ in range(6):
        time.sleep(0.5)
        for window in _windows(app):
            if NO_MIDI in _describe(window)["texts"]:
                _press(_buttons(window)["Abbrechen"])
                time.sleep(1)
                return True
    return False


def _settled(found, seconds=60):
    """The new files once their names stay the same for two seconds. Logic starts under
    one name and may rename the file, for example with a running number."""
    last, still = set(), 0
    for _ in range(int(seconds / 0.5)):
        time.sleep(0.5)
        now = found()
        still = still + 1 if now and now == last else 0
        last = now
        if still >= 4:
            break
    return sorted(last)


def export_track(project, number, track, apply=False):
    """One track as Logic's own audio export into the project's folder. Logic names the
    file after the track and may add a running number, so the new file is looked for."""
    _prepare()
    app = live.logic()
    path = _path(_open_window(app, project))
    if path is None or "/" in track:
        raise NothingWritten("project_never_saved" if path is None else "name_invalid")
    folder = path.parent

    def files():
        return {f for f in folder.iterdir() if f.suffix.lower() == ".wav"
                and f.name.startswith(track)}

    if not apply:
        return {"folder": str(folder), "applied": False}
    before = files()
    _front(app, project)
    logic_tracks._focus(app, project, number, track)
    _menu(app, TRACK, lambda: _windows(app))
    panel = _wait_window(app, lambda w: "Exportieren" in _buttons(w))
    if panel is None:
        raise NothingWritten("export_dialog_did_not_open")
    if not _choose_folder(app, panel, folder):
        _press(_buttons(panel)["Abbrechen"])
        raise NothingWritten("save_folder_is_elsewhere")
    _press(_buttons(panel)["Exportieren"])
    new = _settled(lambda: files() - before)
    if len(new) != 1:
        return {"folder": str(folder), "applied": True, "reached": False,
                "dialogs": [_describe(w) for w in _windows(app)]}
    done = _wait_file(app, new[0])
    if not done and not new[0].exists():  # renamed later than the settling time
        later = _settled(lambda: files() - before, 10)
        if len(later) == 1:
            new, done = later, _wait_file(app, later[0])
    return _result(app, new[0], done, _facts(new[0]))


def _end_bar(dialog, bar):
    """The end position of the bounce range: its first segment counts bars."""
    groups = [e for e in walk(dialog, limit=8)
              if attr(e, "AXRole") == "AXGroup" and label(e).startswith("\t")]
    if len(groups) != 2:
        raise NothingWritten("bounce_range_not_found")
    slider = next(e for e in kids(groups[1]) if attr(e, "AXRole") == "AXSlider")
    for _ in range(2000):
        current = int(attr(slider, "AXValueDescription"))
        if current == bar:
            return
        # Raw values grow linearly with the bar number; bar 1 is the minimum.
        step = ((attr(slider, "AXValue") - attr(slider, "AXMinValue")) / (current - 1)
                if current > 1 else attr(slider, "AXMinValue") / 10)
        _write(slider, attr(slider, "AXValue") + (step if bar > current else -step))
        if int(attr(slider, "AXValueDescription")) == current:
            break
    raise NothingWritten("bounce_range_not_set")


def bounce_project(project, name, end_bar, apply=False):
    """Offline bounce of the mix from the start to the given bar, as one WAV file."""
    _prepare()
    app = live.logic()
    target = _target(app, project, name, ".wav")
    if not apply:
        return {"target": str(target), "applied": False}
    _front(app, project)
    _menu(app, MIX, lambda: _windows(app))
    dialog = _wait_window(app, lambda w: (attr(w, "AXTitle") or "").endswith("bouncen"))
    if dialog is None:
        raise NothingWritten("bounce_dialog_did_not_open")
    try:
        _end_bar(dialog, int(end_bar))
        types = [attr(e, "AXValue") for e in walk(dialog, limit=8)
                 if attr(e, "AXRole") == "AXPopUpButton"]
        if "WAVE" not in types:
            raise NothingWritten("bounce_format_is_not_wave")
    except NothingWritten:
        _press(_buttons(dialog)["Abbrechen"])
        raise
    _press(_buttons(dialog)["OK"])
    panel = _wait_window(app, _is_save_panel)
    if panel is None:
        raise live.LogicError("save_dialog_did_not_open")
    _save_as(app, panel, target)
    done = _wait_file(app, target)
    return _result(app, target, done, _facts(target))


def bounce_track(project, number, track, name, apply=False):
    """Bounce in place into a new track; the original track and its regions stay."""
    _prepare()
    app = live.logic()
    before = [n for _, n, _ in logic_tracks._headers(app, project)]
    if not name or name in before:
        raise NothingWritten("name_invalid")
    header = next((h for n, t, h in logic_tracks._headers(app, project)
                   if (n, t) == (number, track)), None)
    if header is None:
        raise NothingWritten("track_does_not_match")
    if label(header).endswith(", stumm"):  # Logic then creates neither track nor file
        raise NothingWritten("muted_track_gives_no_bounce")
    if not apply:
        return {"before": before, "applied": False}
    _front(app, project)
    logic_tracks._focus(app, project, number, track)
    _menu(app, IN_PLACE, lambda: _windows(app))
    dialog = _wait_window(app, lambda w: "OK" in _buttons(w) and any(
        attr(e, "AXTitle") == "Neue Spur" for e in walk(w, limit=8)))
    if dialog is None:
        raise NothingWritten("bounce_dialog_did_not_open")
    field = next(e for e in walk(dialog, limit=8) if attr(e, "AXRole") == "AXTextField")
    live._ax.AXUIElementSetAttributeValue(field, _string("AXValue"), _string(name))
    new = next(e for e in walk(dialog, limit=8) if attr(e, "AXTitle") == "Neue Spur")
    if not attr(new, "AXValue"):
        _press(new)
    _press(_buttons(dialog)["OK"])
    after = before
    for _ in range(600):
        time.sleep(1)
        if not _windows(app):
            after = [n for _, n, _ in logic_tracks._headers(app, project)]
            if len(after) > len(before):
                break
    return {"before": before, "after": after, "applied": True,
            "reached": len(after) == len(before) + 1 and track in after,
            "dialogs": [_describe(w) for w in _windows(app)]}
