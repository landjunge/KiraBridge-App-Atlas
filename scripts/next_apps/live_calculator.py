"""Supervised live check of the Calculator draft. Takes the screen for about two minutes.

    APPATLAS_GUI_LIVE=1 python3 scripts/next_apps/live_calculator.py

Writes drafts/macos/calculator/live.json. This is an observation log, not a release receipt.
"""

import json
import platform
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, ".")
from appatlas import gui  # noqa: E402

DRAFT = Path("drafts/macos/calculator")
CARD = json.loads((DRAFT / "card.json").read_text(encoding="utf-8"))
PLANS = json.loads((DRAFT / "cases.json").read_text(encoding="utf-8"))["actions"]
APP = CARD["app"]["id"]
ROUTES = {a["id"]: a["routes"][0] for a in CARD["actions"]}
AX = str(Path(tempfile.mkdtemp()) / "ax")
MODES = {"view-basic": ("basic", "cmd+1"), "view-scientific": ("scientific", "cmd+2"),
         "view-programmer": ("programmer", "cmd+3")}


def send(*keys, route=None, **values):
    gui.run(CARD, route or {"kind": "hotkey", "keys": list(keys)}, values)
    time.sleep(0.7)


def read():
    """(mode, display text) from the accessibility tree."""
    out = subprocess.run([AX, APP], capture_output=True, text=True, check=True, timeout=30).stdout
    rows = [line.split("|") for line in out.splitlines() if line.count("|") >= 4]
    mode = next((r[2].split(";")[0].removeprefix("Mode: ") for r in rows
                 if r[2].startswith("Mode: ")), "?")
    shown, inside = [], None
    for row in rows:
        depth = int(row[0])
        if row[2] == "StandardInputView" or row[2].endswith("InputView"):
            inside = depth
        elif inside is not None and depth <= inside:
            inside = None
        elif inside is not None and row[1] == "AXStaticText":
            shown.append(row[4].replace("\u200e", ""))
    return mode, shown[-1] if shown else ""


def move(x, y):
    gui.osascript('const w = Application("System Events").processes.whose({bundleIdentifier: '
                  f'"{APP}"}})[0].windows[0]; const old = w.position(); w.position = [{x}, {y}]; '
                  'JSON.stringify(old)')


def start(mode_key="cmd+1"):
    send(mode_key)
    send("escape", "escape")


def mode_case(action, case):
    wanted = MODES[action][0]
    setup = case["setup"]
    if setup.startswith("Modus"):
        start({"Standard": "cmd+1", "Wissenschaftlich": "cmd+2",
               "Programmieren": "cmd+3"}[setup.split()[1].rstrip(",")])
    else:
        start("cmd+2" if wanted == "basic" else "cmd+1")
        if setup.startswith("eingegeben"):
            send("{n}", n="47")
        else:
            move(1100, 300)
    send(route=ROUTES[action])
    mode, text = read()
    return f"Modus {mode}, Anzeige {text!r}", mode == wanted


WANTED = {"12+7": "19", "9*8": "72", "100/8": "12,5", "5-12": "-7", "1234567+1": "1234568"}


def same(text, wanted):
    return text.replace("\u2212", "-").replace(".", "") == wanted.replace(".", "")


def calculate(action, case):
    start()
    send(route=ROUTES[action], **case["values"])
    _, text = read()
    return repr(text), same(text, WANTED[case["values"]["expression"]])


def clear_all(action, case):
    start()
    setup = case["setup"]
    if setup == "Anzeige 47":
        send("{n}", n="47")
    elif setup == "offene Rechnung 3+4":
        send("{n}", n="3+4")
    elif setup == "Ergebnis nach =":
        send("{n}", "=", n="6*7")
    elif setup.startswith("Fehleranzeige"):
        send("{n}", "=", n="1/0")
    before = read()[1]
    send(route=ROUTES[action])
    after = read()[1]
    send("{n}", "=", n="5")  # nothing pending may survive: 5 = must stay 5
    probe = read()[1]
    return f"vorher {before!r}, nachher {after!r}, dann 5= {probe!r}", (after, probe) == ("0", "5")


def main():
    subprocess.run(["swiftc", "-O", "-o", AX, "scripts/next_apps/ax.swift"], check=True,
                   capture_output=True, timeout=180)
    was_running = subprocess.run(["/usr/bin/pgrep", "-x", "Calculator"],
                                 capture_output=True).returncode == 0
    subprocess.run(["/usr/bin/open", "-b", APP], check=True, timeout=30)
    time.sleep(2)
    log = {"date": date.today().isoformat(), "macos": platform.mac_ver()[0],
           "kind": "observation, not a release receipt", "actions": {}, "probes": []}
    try:
        for action, plan in PLANS.items():
            check = mode_case if action in MODES else calculate if action == "calculate" else clear_all
            rows = []
            for case in plan["cases"]:
                observed, passed = check(action, case)
                rows.append({"id": case["id"], "setup": case["setup"], "values": case["values"],
                             "observed": observed, "passed": passed})
                print(action, case["id"], "ok " if passed else "NO ", observed, flush=True)
            log["actions"][action] = rows
        for name, keys in (("drafted route", ROUTES["calculate"]["keys"]),
                           ("option-escape route", ["opt+escape", "{expression}", "="])):
            start()
            send("{n}", n="3+")
            send(route={"kind": "hotkey", "keys": keys}, expression="12+7")
            text = read()[1]
            log["probes"].append({"route": name, "keys": keys, "setup": "offene Rechnung 3+",
                                  "observed": text, "passed": text == "19"})
            print("probe", name, repr(text), flush=True)
    finally:
        try:
            start()  # leave it as found: basic mode, display cleared
            if not was_running:
                gui.osascript(f'Application("{APP}").quit()')
        finally:
            (DRAFT / "live.json").write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n",
                                             encoding="utf-8")


if __name__ == "__main__":
    main()
