#!/usr/bin/python3 -I
"""Only a fixed Blender script and bounded dimensions. Never open a supplied scene."""
import subprocess
import sys
import tempfile
from pathlib import Path

APP = "/Applications/Blender.app/Contents/MacOS/Blender"


def export(mode, *dims):
    if (len(dims) != {"box": 3, "cylinder": 2}.get(mode)
            or not all(v.isascii() and v.isdecimal() and 1 <= int(v) <= 1000 for v in dims)):
        raise ValueError
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(__file__).resolve().with_name("solid.py")
        target = Path(tmp) / "Solid.obj"
        subprocess.run([APP, "--background", "--factory-startup", "--disable-autoexec",
                        "--offline-mode", "-noaudio", "--python-exit-code", "1",
                        "--python", script, "--", target, mode, *dims], cwd=tmp, timeout=18,
                       env=dict(HOME=tmp, TMPDIR=tmp, PATH="/usr/bin:/bin", BLENDER_USER_RESOURCES=tmp),
                       stdin=subprocess.DEVNULL, capture_output=True, check=True)
        return target.read_bytes()


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(export(*sys.argv[1:]))
    except (ValueError, TypeError, OSError, subprocess.SubprocessError):
        sys.exit("Blender export failed. Expected a box or cylinder with dimensions 1 to 1000.")
