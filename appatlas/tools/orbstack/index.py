#!/usr/bin/python3 -I
"""Read status, version or help without issuing any machine command."""

import hashlib
import subprocess
import sys
from pathlib import Path

CLI = Path("/Applications/OrbStack.app/Contents/MacOS/bin/orbctl")
DIGEST = "7667bf585c16eba8d146598b5e087c23bd0a4f4634d6005c8c1d073bfcad2825"
HELP = {
    "cache",
    "clone",
    "create",
    "default",
    "delete",
    "export",
    "import",
    "info",
    "list",
    "logs",
    "pause",
    "pull",
    "push",
    "rename",
    "restart",
    "resume",
    "run",
    "snapshot",
    "ssh",
    "debug",
    "docker",
    "k8s",
    "apps",
    "config",
    "doctor",
    "login",
    "logout",
    "report",
    "reset",
    "serial",
    "start",
    "status",
    "stop",
    "top",
    "update",
    "usb",
    "help",
    "version",
}


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(65)
    if len(raw) > 64:
        raise ValueError
    term = raw.decode("ascii").strip()
    if term in {"status", "version"}:
        args = [term]
    elif term.startswith("help ") and term[5:] in HELP:
        args = ["help", term[5:]]
    else:
        raise ValueError
    if hashlib.sha256(CLI.read_bytes()).hexdigest() != DIGEST:
        raise ValueError
    result = subprocess.run(
        [str(CLI), *args],
        check=False,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=4,
        env={"HOME": str(Path.home()), "PATH": "/usr/bin:/bin"},
    )
    line = result.stdout.decode().splitlines()[0].strip()
    if term == "status":
        if {0: "Running", 1: "Stopped", 2: "Starting"}.get(result.returncode) != line:
            raise ValueError
    elif result.returncode or not line:
        raise ValueError
    return line


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError, IndexError, subprocess.TimeoutExpired):
        sys.exit("expected status, version or help COMMAND for OrbStack 2.3.1")
