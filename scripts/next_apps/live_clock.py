"""Supervised live check of the Clock draft. Only switches views; alarms stay untouched.

    APPATLAS_GUI_LIVE=1 python3 scripts/next_apps/live_clock.py
"""

import time

from live_common import App

app = App("clock")
NAMES = {a: r["path"][-1] for a, r in app.routes.items()}
VIEW = {n: a for a, n in NAMES.items()}


def selected():
    """Name of the chosen tab; nothing else is read from the window."""
    return next((r[5] for r in app.rows() if r[1] == "AXRadioButton" and r[4] == "1"), "?")


def run_case(action, case):
    setup = case["setup"]
    if setup.startswith("Ansicht "):
        app.send(VIEW[setup.split()[1]])
    else:
        other = next(n for n in VIEW if n != NAMES[action])
        app.send(VIEW[other])
        app.process('p.windows[0].attributes.byName("AXMinimized").value = true')
        time.sleep(1.5)
    before = selected()
    app.send(action, wait=1.2)
    after = selected()
    return f"vorher {before}, nachher {after}", after == NAMES[action]


app.open()
first = selected()
try:
    app.check(run_case)
finally:
    try:
        app.process('p.windows[0].attributes.byName("AXMinimized").value = false')
        app.send(VIEW[first])
        app.quit()
    finally:
        app.save()
