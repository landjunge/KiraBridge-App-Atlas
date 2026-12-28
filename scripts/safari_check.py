"""Native check of the Safari tab card against pages of a local server, in a window of its own.

    python -B -m scripts.safari_check cards/drafts/safari-tabs

The user's windows are compared before and after every case and must be unchanged.
Evidence is written only for actions whose every case passed.
"""

import http.server
import json
import platform
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from appatlas import discover, execpath, package, robot, safari_adapter as safari, schema

TITLES = ("eins", "Ümläute & Zeichen", "mit 'Apostroph'", "lang " + "x" * 60, "[Klammer], #1")


def card():
    def action(name, effect, title, params, capability):
        return {"id": name, "title": title, "effect": effect, "capability": capability,
                "params": {p: {"type": "text"} for p in params},
                "routes": [{"id": "apple-events", "kind": "adapter", "adapter": safari.ADAPTER,
                            "operation": name, "params": {p: "{%s}" % p for p in params}}]}

    app = discover.macos_app("/Applications/Safari.app")[0]
    host = discover.host()
    return {
        "format": "kb-appcard/2", "id": "macos.com.apple.safari.tabs", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.Safari", "name": "Safari (Tabs)"},
        "compat": {"builds": [{"version": app["version"], "build": app["build"]}],
                   "archs": [host["arch"]], "locales": [host["locale"]]},
        "layers": [], "origin": {"author": "KiraBridge App Atlas",
                                 "sources": ["Safari-Skriptwörterbuch, gemessen 25.12.2026"]},
        "actions": [
            action("tabs", "read", "Offene Tabs mit Titel und Adresse auflisten", (), "tabs.list"),
            action("find", "read", "Tab nach Titel oder Adresse finden", ("query",), "tabs.find"),
            action("open", "write", "Adresse in neuem Tab öffnen", ("url",), "tab.open"),
            action("navigate", "write", "Tab auf eine Adresse setzen", ("tab", "url"),
                   "tab.navigate"),
            action("read", "read", "Titel, Adresse und Text eines Tabs lesen", ("tab",),
                   "tab.read"),
            action("select", "write", "Tab nach vorn holen", ("tab",), "tab.select"),
            action("close", "destructive", "Tab schließen", ("tab",), "tab.close"),
        ],
    }


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        name = self.path.strip("/")
        number = int(name.rsplit("-", 1)[-1]) if name[-1:].isdigit() else 0
        body = (f"<meta charset=utf-8><title>{name.split('-')[0]} {TITLES[number % 5]} {number}"
                f"</title><body>Nordlicht {name}").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def script(code):
    done = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", code],
                          capture_output=True, text=True, timeout=30, check=True)
    return json.loads(done.stdout)


WINDOWS = """const S=Application('Safari'); JSON.stringify(S.windows.id().map(i=>{
  try{const w=S.windows.byId(i); return [i, w.tabs.url()]}catch(e){return [i, []]}})
  .filter(x=>x[1].length))"""


def windows():
    return dict((w, urls) for w, urls in script(WINDOWS))


def own_window(url):
    before = set(windows())
    script("const S=Application('Safari'); if(!S.running()) S.launch(); S.Document().make(); '0'")
    time.sleep(0.5)
    made = sorted(set(windows()) - before)
    if len(made) != 1:
        raise SystemExit("could not tell the own window apart")
    return made[0]


def main(out):
    out = Path(out).resolve()
    value = card()
    schema.validate(value)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    routes = {a["id"]: a["routes"][0] for a in value["actions"]}
    mine = own_window(base)
    others = {w: u for w, u in windows().items() if w != mine}
    count = 0

    def run(name, **values):
        return safari.run(routes[name], values)

    def front():
        if next(iter(windows()), None) != mine:
            raise SystemExit("the own window is no longer in front; stopped")

    def opened(kind):
        nonlocal count
        count += 1
        front()
        url = f"{base}{kind}-{count}"
        reply = run("open", url=url)
        assert reply["accepted"] and reply["value"]["loaded"], reply
        return url, reply["value"], reply["metrics"]["ms"]

    def refused(name, **values):
        try:
            reply = run(name, **values)
        except safari.Blocked:
            return True
        return not reply["accepted"]

    def mine_urls():
        return [u for u in windows()[mine] if u and u.startswith(base)]

    control, _, _ = opened("Kontrolle")

    def untouched():
        now = windows()
        return control in now[mine] and all(now.get(w) == u for w, u in others.items())

    def positive(name, number):
        """(passed, milliseconds of the action itself)"""
        if name == "open":
            url, got, ms = opened("neu")
            return got["url"] == url and url in mine_urls() and got["current"], ms
        url, got, _ = opened("ziel")
        title = got["title"]
        if name == "tabs":
            reply = run("tabs")
            return any(t["url"] == url and t["title"] == title for t in reply["value"]), \
                reply["metrics"]["ms"]
        if name == "find":
            reply = run("find", query=url if number % 2 else url.upper())
            return [t["url"] for t in reply["value"]] == [url], reply["metrics"]["ms"]
        target = [got["tab"], url, title, url.removeprefix(base), title.upper()][number]
        if name == "read":
            reply = run("read", tab=target)
            return reply["accepted"] and reply["value"]["url"] == url \
                and f"Nordlicht ziel-{count}" in reply["value"]["text"], reply["metrics"]["ms"]
        if name == "navigate":
            goal = f"{base}weiter-{count}"
            reply = run("navigate", tab=target, url=goal)
            return reply["accepted"] and reply["value"]["loaded"] \
                and reply["value"]["url"] == goal and goal in mine_urls() \
                and url not in mine_urls(), reply["metrics"]["ms"]
        if name == "select":
            opened("davor")
            reply = run("select", tab=target)
            current = run("read", tab="front")["value"]["url"]
            return reply["accepted"] and current == url, reply["metrics"]["ms"]
        before = mine_urls()
        reply = run("close", tab=target)
        before.remove(url)
        return reply["accepted"] and reply["verification"] == "absent" \
            and mine_urls() == before, reply["metrics"]["ms"]

    def negative(name):
        before = windows()
        if name == "tabs":
            ok = refused("find", query="")
        elif name == "find":
            ok = run("find", query=base + "fehlt")["value"] == []
        elif name == "open":
            ok = refused("open", url="javascript:alert(1)") and refused("open", url="file:///etc")
        elif name == "navigate":
            ok = refused("navigate", tab=base + "fehlt", url=base + "a-1")
        else:  # several pages of this run match: nothing may happen
            ok = refused(name, tab=base) and refused(name, tab=base + "fehlt")
        return ok and windows() == before

    receipts, done, table = [], [], []
    try:
        for action in value["actions"]:
            name, route = action["id"], action["routes"][0]
            results = [positive(name, number) for number in range(5)]
            cases = {"positive": "pass" if all(r[0] for r in results) else "fail",
                     "negative": "pass" if negative(name) else "fail",
                     "control_unchanged": "pass" if untouched() else "fail"}
            times = sorted(r[1] for r in results)
            table.append((name, cases, [r[0] for r in results], round(statistics.median(times))))
            print(*table[-1], flush=True)
            if set(cases.values()) != {"pass"}:
                continue
            host = discover.host()
            build = value["compat"]["builds"][0]
            host.update(build)
            receipts.append({
                "format": "kb-receipt/1", "mode": "native", "action": name, "route": route["id"],
                "digest": schema.action_digest(value, action, route),
                "plan_sha256": schema.digest(Path(__file__).read_bytes()),
                "oracle": "local_server+separate_apple_events_read",
                "host": {k: host[k]
                         for k in ("platform", "os", "arch", "locale", "version", "build")},
                "utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "python": platform.python_version(), "runs": 5, "passed": 5, "variants": 5,
                "cases": cases,
                "metrics": {"p50_ms": round(statistics.median(times), 1),
                            "p95_ms": round(times[-1], 1)},
                "ack_reliable": True,
                "path": execpath.fingerprint("adapter", safari.ADAPTER),
                "adapter": {"library": "app-atlas", "adapter": safari.ADAPTER,
                            "sha256": safari.fingerprint()}})
            done.append(name)
    finally:
        script(f"Application('Safari').windows.byId({mine}).close(); '0'")
        server.shutdown()
    if done:
        value = {**value, "actions": [a for a in value["actions"] if a["id"] in done]}
        out.mkdir(parents=True, exist_ok=True)
        robot.checkpoint(out, value, receipts)
        (out / f"{value['id']}-{value['version']}.kbcard").write_bytes(
            package.build(value, receipts))
    print("verified", len(done), "of 7")


if __name__ == "__main__":
    main(sys.argv[1])
