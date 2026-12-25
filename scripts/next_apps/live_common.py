"""Shared by the supervised live checks: accessibility reader, cases, observation log."""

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

AX = str(Path(tempfile.mkdtemp()) / "ax")


class App:
    def __init__(self, folder):
        self.folder = Path("drafts/macos", folder)
        self.card = json.loads((self.folder / "card.json").read_text(encoding="utf-8"))
        self.plans = json.loads((self.folder / "cases.json").read_text(encoding="utf-8"))["actions"]
        self.id = self.card["app"]["id"]
        self.routes = {a["id"]: a["routes"][0] for a in self.card["actions"]}
        self.log = {"date": date.today().isoformat(), "macos": platform.mac_ver()[0],
                    "kind": "observation, not a release receipt", "actions": {}, "probes": []}
        self.was_running = False

    def open(self):
        if not Path(AX).exists():
            subprocess.run(["swiftc", "-O", "-o", AX, "scripts/next_apps/ax.swift"], check=True,
                           capture_output=True, timeout=180)
        self.was_running = self.js(
            f'Application("{self.id}").running()') == "true"
        subprocess.run(["/usr/bin/open", "-b", self.id], check=True, timeout=30)
        time.sleep(3)

    def quit(self):
        if not self.was_running:
            self.js(f'Application("{self.id}").quit()')

    @staticmethod
    def js(source):
        return gui.osascript(source)

    def process(self, expression):
        return self.js('const p = Application("System Events").processes.whose({bundleIdentifier: '
                       f'"{self.id}"}})[0]; {expression}')

    def rows(self):
        """[depth, role, identifier, title, value, description, selected, size] per element."""
        out = subprocess.run([AX, self.id], capture_output=True, text=True, check=True,
                             timeout=30).stdout
        return [r for r in (line.split("|") for line in out.splitlines()) if len(r) == 8]

    def send(self, action=None, route=None, wait=0.8, **values):
        gui.run(self.card, route or self.routes[action], values)
        time.sleep(wait)

    def keys(self, *keys, **values):
        self.send(route={"kind": "hotkey", "keys": list(keys)}, **values)

    def check(self, run_case):
        """run_case(action_id, case) -> (observed text, passed)."""
        for action, plan in self.plans.items():
            rows = self.log["actions"].setdefault(action, [])
            for case in plan["cases"]:
                observed, passed = run_case(action, case)
                rows.append({"id": case["id"], "setup": case["setup"], "values": case["values"],
                             "observed": observed, "passed": passed})
                print(action, case["id"], "ok " if passed else "NO ", observed, flush=True)

    def save(self):
        (self.folder / "live.json").write_text(
            json.dumps(self.log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
