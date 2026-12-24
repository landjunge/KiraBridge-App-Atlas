"""Load instruments on a throw-away Logic channel and record their Controls view.

    logic_controls.py CHANNEL DIR "Menü/Pfad" ["Menü/Pfad" ...]

CHANNEL is the exact mixer name of an EMPTY TEST track (mixer open, German UI).
The instrument on that channel is replaced. A menu path is the instrument slot
menu, e.g. "Synthesizer/ES2 (Synthesizer 2)" or "AU-Instrumente/reFX/Nexus".

For every numeric slider one step is written and taken back. Nothing is saved,
played or sent as MIDI. One card per instrument is written into DIR.
"""

import ctypes
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import logic_synth as L

ax = L.ax
A = L.attr


def press_later(element):
    """AXPress on a menu button only returns when the menu closes again."""
    threading.Thread(target=L.press, args=(element,), daemon=True).start()


def cancel(element):
    ax.AXUIElementPerformAction(element, L.cfstr("AXCancel"))


class Logic:
    def __init__(self, channel):
        pid = subprocess.run(["pgrep", "-x", "Logic Pro"], capture_output=True,
                             text=True).stdout.split()
        if not pid:
            sys.exit("Logic Pro läuft nicht.")
        self.app = ax.AXUIElementCreateApplication(int(pid[0]))
        self.channel = channel
        self.index = None  # loading renames the channel; its position stays

    def front(self):
        true = ctypes.c_void_p.in_dll(L.cf, "kCFBooleanTrue")
        ax.AXUIElementSetAttributeValue(self.app, L.cfstr("AXFrontmost"), true)
        time.sleep(1)

    def windows(self):
        return A(self.app, "AXWindows") or []

    def dialogs(self):
        return [w for w in self.windows() if A(w, "AXSubrole") == "AXDialog"]

    def close_dialogs(self):
        for window in self.dialogs():
            for element in A(window, "AXChildren") or []:
                if A(element, "AXDescription") == "Schließen":
                    L.press(element)
        time.sleep(1)

    def popups(self, element, depth=0):
        """Open popup menus; the menu bar is skipped."""
        for child in A(element, "AXChildren") or []:
            role = A(child, "AXRole")
            if role == "AXMenu":
                yield child
            elif depth < 3 and role != "AXMenuBar":
                yield from self.popups(child, depth + 1)

    def submenu_items(self, item):
        children = [c for c in A(item, "AXChildren") or [] if A(c, "AXRole") == "AXMenu"]
        return children[0] if children else None

    def slot(self):
        """The instrument slot: the element before the MIDI effect slot."""
        for _ in range(20):
            # The inspector shows the same strip; only the mixer's opens menus.
            for window in self.windows():
                for mixer in L.walk(window):
                    if A(mixer, "AXRole") != "AXLayoutArea" or A(mixer, "AXDescription") != "Mixer":
                        continue
                    strips = A(mixer, "AXChildren") or []
                    if len(strips) < 3:
                        continue
                    if self.index is None:
                        names = [A(s, "AXDescription") for s in strips]
                        if names.count(self.channel) != 1:
                            continue
                        self.index = names.index(self.channel)
                    kids = A(strips[self.index], "AXChildren") or []
                    for i, kid in enumerate(kids):
                        if A(kid, "AXDescription") == "MIDI-Plug-in" and i:
                            return kids[i - 1]
            time.sleep(1)
        raise RuntimeError(f"Kanal '{self.channel}' nicht im Mixer gefunden")

    def load(self, path):
        self.close_dialogs()
        for menu in list(self.popups(self.app)):
            cancel(menu)
        self.front()
        slot = self.slot()
        button = slot
        if A(slot, "AXRole") != "AXButton":
            button = [c for c in A(slot, "AXChildren") if A(c, "AXDescription") == "Liste"][0]
        press_later(button)
        menu = None
        for _ in range(30):
            time.sleep(0.4)
            menu = next(self.popups(self.app), None)
            if menu is not None:
                break
        if menu is None:
            raise RuntimeError("Instrumentenmenü ging nicht auf")
        node, names = menu, path.split("/")
        for name in names:
            match = []
            for _ in range(10):
                match = [i for i in A(node, "AXChildren") or [] if A(i, "AXTitle") == name]
                if match:
                    break
                time.sleep(0.3)
            if not match:
                cancel(menu)
                raise RuntimeError(f"Menüeintrag '{name}' fehlt")
            item = match[0]
            node = self.submenu_items(item)
        if node is not None:  # channel format submenu
            variants = A(node, "AXChildren") or []
            stereo = [v for v in variants if A(v, "AXTitle") == "Stereo"]
            item = (stereo or variants or [item])[0]
        press_later(item)
        time.sleep(7)

    def open_window(self):
        if not self.dialogs():
            slot = self.slot()
            buttons = [c for c in A(slot, "AXChildren") or []
                       if A(c, "AXRole") == "AXButton" and A(c, "AXDescription") != "Liste"]
            press_later(buttons[0])
        for _ in range(40):
            time.sleep(0.5)
            if self.dialogs():
                return self.dialogs()[0]
        raise RuntimeError("Plug-in-Fenster ging nicht auf")

    def controls_view(self, window):
        for element in A(window, "AXChildren") or []:
            if A(element, "AXRole") == "AXMenuButton" and A(element, "AXTitle") != "Regler":
                press_later(element)
                time.sleep(1)
                items = [e for e in L.walk(element) if A(e, "AXRole") == "AXMenuItem"]
                match = [e for e in items if A(e, "AXTitle") == "Regler"]
                if not match:
                    for child in A(element, "AXChildren") or []:
                        cancel(child)
                    raise RuntimeError("Ansicht 'Regler' wird nicht angeboten")
                press_later(match[0])
                time.sleep(2)


def parameters(window):
    """Like logic_synth.Window.parameters, but every row keeps a unique id."""
    section, result, seen = "", [], {}
    for row in (e for e in L.walk(window) if A(e, "AXRole") == "AXRow"):
        parts = [(A(e, "AXRole"), e) for e in L.walk(row)]
        texts = [A(e, "AXValue") for role, e in parts if role == "AXStaticText"]
        texts = [t for t in texts if isinstance(t, str)]
        if not texts:
            continue
        controls = [(r, e) for r, e in parts
                    if r in ("AXPopUpButton", "AXSlider", "AXCheckBox", "AXRadioButton")]
        if not controls:
            section = texts[0]
            continue
        label = texts[0].rstrip(":")
        key = L.slug(label) or "parameter"
        seen[key] = seen.get(key, 0) + 1
        entry = {"id": key if seen[key] == 1 else f"{key}_{seen[key]}",
                 "name": label, "section": section}
        kind, element = controls[0]
        if kind == "AXSlider":
            shown = [A(e, "AXDescription") or A(e, "AXValue") for r, e in parts if r == "AXGroup"]
            shown = [s for s in shown if isinstance(s, str) and s.strip()]
            entry.update(type="number", value=shown[0].strip() if shown else None,
                         raw=A(element, "AXValue"), raw_min=A(element, "AXMinValue"),
                         raw_max=A(element, "AXMaxValue"))
        elif kind == "AXPopUpButton":
            entry.update(type="choice", value=A(element, "AXValue"))
        elif kind == "AXCheckBox":
            entry.update(type="switch", value=bool(A(element, "AXValue")))
        else:
            names = [A(e, "AXTitle") or A(e, "AXDescription") for _, e in controls]
            active = [n for n, (_, e) in zip(names, controls) if A(e, "AXValue")]
            entry.update(type="option", choices=names, value=(active or [None])[0])
        entry["enabled"] = A(element, "AXEnabled") is not False
        entry["_element"] = element
        result.append(entry)
    return result


def roundtrip(slider):
    """One step up (or down at the end) and back again."""
    before = A(slider, "AXValue")
    if not isinstance(before, float):
        return "no_value"
    for direction in (1, -1):
        if L.step(slider, direction):
            L.set_raw(slider, before)
            return "verified" if A(slider, "AXValue") == before else "not_restored"
    return "no_effect"


def record(logic, path, budget=420):
    logic.load(path)
    window = logic.open_window()
    logic.controls_view(window)
    window = logic.dialogs()[0]
    rows, started = parameters(window), time.time()
    for entry in rows:
        element = entry.pop("_element")
        if entry["type"] == "number" and entry["enabled"] and time.time() - started < budget:
            entry["write_step"] = roundtrip(element)
        else:
            entry["write_step"] = "not_tested"
    name = path.split("/")[-1]
    return {
        "schema": "kb-synthcard/1",
        "instrument": name,
        "host": "Logic Pro 12.2, Controls view, German UI",
        "menu_path": path.split("/"),
        "evidence": {
            "parameters": "read_in_logic",
            "write_in_logic": "one_step_and_back_per_numeric_slider",
            "audible": "not_tested",
        },
        "parameter_count": len(rows),
        "write_verified_count": sum(r["write_step"] == "verified" for r in rows),
        "parameters": rows,
    }


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    channel, target, paths = argv[0], Path(argv[1]), argv[2:]
    target.mkdir(parents=True, exist_ok=True)
    logic = Logic(channel)
    for path in paths:
        name = path.split("/")[-1]
        try:
            card = record(logic, path)
            if not card["parameters"]:
                raise RuntimeError("keine Parameterzeilen im Fenster")
            (target / f"{L.slug(name)}.json").write_text(
                json.dumps(card, ensure_ascii=False, indent=1) + "\n")
            print(name, "OK", card["parameter_count"], "Parameter,",
                  card["write_verified_count"], "geschrieben", flush=True)
        except (RuntimeError, IndexError, TypeError) as error:
            print(name, "FEHLER", type(error).__name__, error, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
