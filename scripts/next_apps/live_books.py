"""Supervised live check of the Books draft in the own test book (test_epub.py), already open.

    APPATLAS_GUI_LIVE=1 python3 scripts/next_apps/live_books.py
"""

import re
import time

from live_common import App

app = App("books")


def marks():
    """Global page numbers (1..50) of the test pages on screen; only own markers are read."""
    found = (re.search(r"ATLASMARKE-K(\d)-S(\d\d)", r[4]) for r in app.rows())
    return sorted((int(m[1]) - 1) * 10 + int(m[2]) for m in found if m)


def height():
    """Height of the first marked line: grows with the font size."""
    return next((int(r[7].split("x")[1]) for r in app.rows() if "ATLASMARKE" in r[4]), 0)


def chapters_listed():
    return len({r[5].split(",")[0] for r in app.rows()
                if r[1] == "AXHeading" and r[5].startswith("Atlaskapitel")})


def popovers():
    return sum(r[1] == "AXPopover" for r in app.rows())


def bookmarked():
    return any(r[5] == "Lesezeichen entfernen" for r in app.rows())


def press(*keys, wait=1.2):
    app.keys(*keys, wait=wait)


def start():
    press("escape")
    for _ in range(40):
        before = marks()
        if before[:1] == [1]:
            return
        press("opt+left")
        if marks() == before:  # no earlier chapter: turn single pages
            press("left")
    raise RuntimeError("could not return to the first page")


def end():
    for _ in range(10):
        before = marks()
        press("right")
        if marks() == before or not marks():
            if not marks():
                press("left")
            return


def go(setup):
    start()
    if "Kapitel 1, letzte Seite" in setup or "Kapitel 2, Seite 1" in setup:
        press("opt+right")
    elif "Kapitel 3" in setup:
        for key in ("opt+right", "opt+right", "right", "right"):
            press(key)
    elif "letzte" in setup:
        for _ in range(4):
            press("opt+right")
        end()


def fullscreen(on):
    app.process('const w = p.windows.whose({name: "Atlas Testbuch"})[0]; '
                f'w.attributes.byName("AXFullScreen").value = {str(on).lower()}')
    time.sleep(3)


def turn(action, case):
    setup = case["setup"]
    bigger = "vergr" in setup
    if bigger:
        press("cmd++")
    go(setup)
    old = marks()
    app.send(action, wait=1.5)
    new = marks()
    if bigger:
        press("cmd+-")
    if action == "page-next":
        passed = (new == old or not new) if old[-1] == 50 else new[:1] == [old[-1] + 1]
    elif action == "page-previous":
        passed = new == old if old[0] == 1 else new[-1:] == [old[0] - 1]
    else:
        chapter = (old[-1] - 1) // 10 + 1
        passed = new == old if chapter == 5 else chapter * 10 + 1 in new
    return f"Seiten {old} -> {new}", passed


def contents(action, case):
    setup = case["setup"]
    go(setup)
    if "Vollbild" in setup:
        fullscreen(True)
    if "bereits offen" in setup:
        app.send(action, wait=2)
    app.send(action, wait=2)
    seen = chapters_listed(), popovers()
    press("escape", wait=1.5)
    if "Vollbild" in setup:
        fullscreen(False)
    return f"{seen[0]} Testkapitel in {seen[1]} Aufklappfenster", seen == (5, 1)


def bookmark(action, case):
    setup = case["setup"]
    go(setup)
    if "Vollbild" in setup:
        fullscreen(True)
    if setup.endswith("Seite mit Lesezeichen"):
        press("cmd+d")
    before = bookmarked()
    app.send(action, wait=1.5)
    after = bookmarked()
    if after:
        press("cmd+d")  # leave no bookmark behind
    if "Vollbild" in setup:
        fullscreen(False)
    return f"Lesezeichen vorher {before}, nachher {after}", after != before


def font(action, case):
    setup = case["setup"]
    go("Kapitel 1, Seite 1")
    for key, times in (("cmd+-", 12 if "kleinste" in setup else 2 if "zweimal" in setup else 0),
                       ("cmd++", 12 if "größte" in setup else 0)):
        for _ in range(times):
            press(key, wait=0.5)
    if "Vollbild" in setup:
        fullscreen(True)
    time.sleep(1.5)
    old = height()
    app.send(action, wait=2)
    new = height()
    if "Vollbild" in setup:
        fullscreen(False)
    press("cmd+0", wait=1.5)
    return f"Zeilenhöhe {old} -> {new}", new == old if "größte" in setup else new > old


def run_case(action, case):
    if action.startswith(("page-", "chapter-")):
        return turn(action, case)
    handler = {"contents-show": contents, "bookmark-toggle": bookmark, "font-bigger": font}
    return handler[action](action, case)


app.open()
original = height()
try:
    app.check(run_case)
finally:
    try:
        start()
        for key in ("cmd+0",):
            press(key, wait=1.5)
        for _ in range(12):  # back to the size found at the start
            if height() == original:
                break
            press("cmd+-" if height() > original else "cmd++", wait=0.8)
        app.log["probes"].append({"route": "restore font size",
                                  "observed": f"{original} -> {height()}",
                                  "passed": height() == original})
    finally:
        app.save()
