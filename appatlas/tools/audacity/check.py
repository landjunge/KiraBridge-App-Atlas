#!/usr/bin/python3 -I
"""Run the built-in Audacity diagnostics with no caller-supplied paths or options."""
import subprocess
import sys
import tempfile

APP = "/Applications/Audacity 4.app/Contents/MacOS/audacity"
COMMAND = {"version": "--long-version", "nyquist": "--plugin-registration-self-test"}


def report(mode):
    option = COMMAND[mode]
    with tempfile.TemporaryDirectory() as home:
        env = dict(HOME=home, XDG_CONFIG_HOME=home, XDG_DATA_HOME=home, PATH="/usr/bin:/bin")
        result = subprocess.run([APP, option], env=env, cwd=home, timeout=12, check=True,
                                capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if mode == "version":
        if not result.stdout.startswith("Audacity4 ") or "Build:" not in result.stdout:
            raise ValueError
        return result.stdout.strip()
    if "SUCCESS: Found nyquist.lsp at " not in result.stderr:
        raise ValueError
    return "Nyquist initialization passed"


if __name__ == "__main__":
    try:
        mode, = sys.argv[1:]
        print(report(mode))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError):
        sys.exit("Audacity diagnostic failed")
