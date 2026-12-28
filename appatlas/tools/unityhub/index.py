#!/usr/bin/python3 -I
"""Verify one exact installed version without opening the Unity project."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = "/Applications/Unity Hub.app/Contents/Resources/cli/unity"


def verify(source):
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 4096:
        raise ValueError
    lines = source.read_text(encoding="utf-8-sig").strip().splitlines()
    if not 1 <= len(lines) <= 2:
        raise ValueError
    match = re.fullmatch(r"m_EditorVersion: ([0-9]{1,4}\.[0-9]{1,3}\.[0-9]{1,4}[abfp][0-9]{1,4})", lines[0])
    if not match:
        raise ValueError
    version = match[1]
    if len(lines) == 2 and not re.fullmatch(
        "m_EditorVersionWithRevision: " + re.escape(version) + r" \([a-fA-F0-9]{7,40}\)", lines[1]
    ):
        raise ValueError
    with tempfile.TemporaryDirectory() as home:
        result = subprocess.run(
            [CLI, "--non-interactive", "--no-banner", "--json", "editors", "verify", version],
            env={"HOME": home, "XDG_CONFIG_HOME": home, "PATH": "/usr/bin:/bin",
                 "UNITY_NO_PAGER": "1"}, cwd=home, capture_output=True, check=True, timeout=10,
        )
    reply = json.loads(result.stdout)
    data = reply["data"]
    if (reply["success"] is not True or reply["command"] != "editors verify"
            or data["version"] != version or data["ok"] is not True):
        raise ValueError
    parts = data["components"]
    if not any(item["component"] == "editor" for item in parts):
        raise ValueError
    if not all(item["status"] == "ok" and Path(item["path"]).exists() for item in parts):
        raise ValueError
    print("Verified Unity Editor " + version)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        verify(Path(sys.argv[2]))
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError):
        sys.exit("Cannot confirm installed editor and components for this ProjectVersion.txt")
