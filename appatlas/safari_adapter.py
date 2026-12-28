"""Safari tabs through one fixed Apple events script: resolve, act and read back in one call.

Adapter ``macos.safari``. The caller names a tab by "front", a reference from an earlier
reply, its URL, its title or a part of either; several matches change nothing.
"""

import json
import os
import select
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from .schema import digest

ADAPTER = "macos.safari"
DRIVER = Path(__file__).with_name("safari_driver.js")
# operation -> (changes something, parameters)
OPERATIONS = {
    "tabs": (False, ()),
    "find": (False, ("query",)),
    "open": (True, ("url",)),
    "navigate": (True, ("tab", "url")),
    "read": (False, ("tab",)),
    "select": (True, ("tab",)),
    "close": (True, ("tab",)),
}
WAIT_MS = 8000
TEXT_LIMIT = 20000
TIMEOUT = 30


class Blocked(Exception):
    """Nothing was executed."""


class Uncertain(Exception):
    """Something may have changed and it is unknown what."""


def fingerprint():
    files = (Path(__file__), DRIVER)
    return digest(b"".join(f.read_bytes().replace(b"\r\n", b"\n") for f in files))


def check(name, value):
    if not isinstance(value, str) or not value.strip() or len(value) > 2000:
        raise Blocked(f"{name} must be a short text")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise Blocked(f"{name} must not contain control characters")
    if name == "url":
        # Only the web: no script, data or file addresses.
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.netloc or " " in value:
            raise Blocked("url must be an http or https address")


class Driver:
    """The script process, started on first use and replaced after any failure."""

    def __init__(self):
        self.process, self.lock = None, threading.Lock()

    def stop(self):
        process, self.process = self.process, None
        if process is not None:
            process.kill()
            process.wait()
            process.stdin.close()
            process.stdout.close()

    def __call__(self, request):
        """The reply line. Raises OSError; the request is never sent twice."""
        with self.lock:
            if self.process is None or self.process.poll() is not None:
                self.stop()
                self.process = subprocess.Popen(
                    ["/usr/bin/osascript", "-l", "JavaScript", str(DRIVER), "--serve"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            try:
                self.process.stdin.write(json.dumps(request).encode() + b"\n")
                self.process.stdin.flush()
                out, deadline = b"", time.monotonic() + TIMEOUT
                while not out.endswith(b"\n"):
                    left = deadline - time.monotonic()
                    if left <= 0 or not select.select([self.process.stdout], [], [], left)[0]:
                        raise TimeoutError("no reply")
                    piece = os.read(self.process.stdout.fileno(), 65536)
                    if not piece:
                        raise OSError("the script process ended")
                    out += piece
                return out
            except BaseException:
                self.stop()
                raise


DRIVE = Driver()


def run(route, values, send=DRIVE):
    begun = time.perf_counter()
    spec = OPERATIONS.get(route.get("operation"))
    if route.get("adapter") != ADAPTER or not spec or set(route["params"]) != set(spec[1]):
        raise Blocked("not a Safari route")
    changes, names = spec
    wanted = {name: values[name] for name in names}
    for name, value in wanted.items():
        check(name, value)
    request = {"operation": route["operation"], "values": wanted, "wait_ms": WAIT_MS,
               "limit": TEXT_LIMIT}
    try:
        reply = json.loads(send(request))
    except (OSError, ValueError) as exc:
        if changes:
            raise Uncertain(type(exc).__name__) from None
        raise Blocked(f"safari_unreachable: {type(exc).__name__}") from None
    if reply.pop("changed", False):
        raise Uncertain(str(reply.get("error")))
    reply.setdefault("value", None)
    reply["metrics"] = {"ms": (time.perf_counter() - begun) * 1000}
    return reply
