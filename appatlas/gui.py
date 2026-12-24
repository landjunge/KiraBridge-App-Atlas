"""Draft runner for routes that act on an app's window: hotkey, menu, url and shortcut.

DRAFT. Only the Calculator hotkeys have been observed live (drafts/macos/calculator/live*.json).
It is not wired into runners.py, so neither Atlas nor KiraBridge executes it.
``steps`` turns a route into plain steps and has no effect. ``run`` executes them only when
APPATLAS_GUI_LIVE=1 is set, and never while Logic Pro is in front.
"""

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

from .schema import PLACEHOLDER

LIVE = "APPATLAS_GUI_LIVE"
PROTECTED = ("com.apple.logic10",)  # never take the screen from a running Logic check
MODIFIERS = {"cmd": "command down", "shift": "shift down", "opt": "option down",
             "ctrl": "control down"}
KEY_CODES = {"left": 123, "right": 124, "down": 125, "up": 126, "space": 49, "delete": 51,
             "escape": 53, "return": 36, "pageup": 116, "pagedown": 121}
FRONT = ('ObjC.import("AppKit"); ObjC.unwrap('
         '$.NSWorkspace.sharedWorkspace.frontmostApplication.bundleIdentifier)')


class Refused(RuntimeError):
    """Nothing further was sent."""


def combo(text):
    """'cmd+shift+d' -> {"key": "d", "using": [...]}; a name from KEY_CODES gives its code."""
    *held, key = text.split("+") if text != "+" else ["+"]
    if text.endswith("++"):  # "cmd++" means command and the plus key
        held, key = text[:-2].split("+"), "+"
    if any(m not in MODIFIERS for m in held) or not (len(key) == 1 or key in KEY_CODES):
        raise ValueError(f"unknown key combination {text!r}")
    found = {"code": KEY_CODES[key]} if key in KEY_CODES else {"key": key}
    return {"op": "key", **found, "using": [MODIFIERS[m] for m in held]}


def steps(card, route, values):
    bundle = card["app"]["id"]
    kind = route["kind"]
    if kind == "url":
        url = PLACEHOLDER.sub(lambda m: quote(str(values[m[1]]), safe=","), route["url"])
        return [{"op": "open_url", "url": url}]
    if kind == "shortcut":
        return [{"op": "run_shortcut", "name": route["name"],
                 "input": {k: v for k, v in values.items() if k != "target"}}]
    head = [{"op": "activate", "bundle": bundle}, {"op": "require_front", "bundle": bundle}]
    if kind == "menu":
        return head + [{"op": "menu", "bundle": bundle, "path": list(route["path"])}]
    if kind != "hotkey":
        raise ValueError(f"no draft runner for route kind {kind}")
    keys = route["keys"] if isinstance(route["keys"], list) else [route["keys"]]
    sent = []
    for item in keys:
        found = PLACEHOLDER.fullmatch(item)
        sent.append({"op": "type", "text": str(values[found[1]])} if found else combo(item))
    return head + sent


def script(step):
    """JavaScript for one step; values travel as JSON literals, never as code."""
    s = json.dumps(step)
    return f'''const s = {s};
const events = Application("System Events");
if (s.op === "activate") Application(s.bundle).activate();
else if (s.op === "key" && s.code !== undefined) events.keyCode(s.code, {{using: s.using}});
else if (s.op === "key") events.keystroke(s.key, {{using: s.using}});
else if (s.op === "type") events.keystroke(s.text);
else if (s.op === "menu") {{
  const process = events.processes.whose({{bundleIdentifier: s.bundle}})[0];
  let item = process.menuBars[0].menuBarItems.byName(s.path[0]).menus[0];
  for (const name of s.path.slice(1, -1)) item = item.menuItems.byName(name).menus[0];
  item.menuItems.byName(s.path[s.path.length - 1]).click();
}}'''


def osascript(source):
    done = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", source],
                          capture_output=True, text=True, timeout=20)
    if done.returncode:
        raise Refused(done.stderr.strip()[-200:])
    return done.stdout.strip()


def perform(step, call=osascript):
    if step["op"] == "open_url":
        subprocess.run(["/usr/bin/open", step["url"]], check=True, timeout=20)
    elif step["op"] == "run_shortcut":
        with tempfile.TemporaryDirectory() as tmp:
            given = Path(tmp, "input.json")
            given.write_text(json.dumps(step["input"]), encoding="utf-8")
            subprocess.run(["/usr/bin/shortcuts", "run", step["name"], "-i", str(given)],
                           check=True, timeout=60)
    else:
        call(script(step))


def run(card, route, values, call=osascript, act=perform, environ=None):
    """Executes the steps once. Stops before any key if the wrong app is in front."""
    environ = os.environ if environ is None else environ
    if environ.get(LIVE) != "1":
        raise Refused(f"draft runner: set {LIVE}=1 for a supervised live check")
    planned = steps(card, route, values)
    if call(FRONT) in PROTECTED:
        raise Refused("Logic Pro is in front")
    for step in planned:
        if step["op"] == "require_front":  # activation takes a moment
            for _ in range(20):
                if call(FRONT) == step["bundle"]:
                    break
                time.sleep(0.15)
            else:
                raise Refused("the target app did not come to the front")
        elif step["op"] in ("key", "type", "menu"):
            if call(FRONT) != card["app"]["id"]:
                raise Refused("the target app is not in front")
        if step["op"] != "require_front":
            act(step)
    return planned
