#!/usr/bin/python3 -I
"""Fixed statistics mode, never apply a patch or consult a real repository."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

GIT = "/Applications/GitHub Desktop.app/Contents/Resources/app/git/bin/git"


def stats(source):
    with source.open("rb") as stream:
        patch = stream.read(1048577)
    if len(patch) > 1048576 or not patch.startswith((b"diff --git ", b"--- ")):
        sys.exit("expected a unified diff of up to 1 MiB")
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run([GIT, "apply", "--numstat", "-z", "-"], cwd=work, check=False,
                                env={"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
                                     "GIT_CEILING_DIRECTORIES": str(Path(work).resolve().parent)},
                                input=patch, capture_output=True, timeout=5)
    if result.returncode or not result.stdout.endswith(b"\x00"):
        sys.exit("invalid or unsupported patch")
    rows = []
    for line in result.stdout[:-1].split(b"\x00"):
        add, remove, name = line.decode("utf-8").split("\t", 2)
        binary = add == remove == "-"
        rows.append({"file": name, "added": None if binary else int(add),
                     "removed": None if binary else int(remove)})
    return rows


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "stats":
        sys.exit("expected stats and one patch")
    try:
        print(json.dumps(stats(Path(sys.argv[2])), ensure_ascii=False))
    except (ValueError, OSError, subprocess.TimeoutExpired):
        sys.exit("cannot report patch statistics with GitHub Desktop")
