#!/usr/bin/python3 -I
"""List a single, bounded Microsoft cabinet without starting Wine."""
import hashlib
import os
import pwd
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

# HOME is the private job directory. Resolve only the installed executable, never a project copy.
BASE = Path(pwd.getpwuid(os.getuid()).pw_dir) / "Applications/CrossOver.app/Contents/SharedSupport"
CAB = BASE / "CrossOver/CrossOver-Hosted Application/cabextract"
DIGEST = "5227bd48b91fae81a03b095a81713fb23a362e0145bd7ea41609fe6ed8d2280c"


def catalog(source):
    if CAB.resolve() != CAB or hashlib.sha256(CAB.read_bytes()).hexdigest() != DIGEST:
        raise ValueError
    with source.open("rb") as f:
        data = f.read(16 * 1024**2 + 1)
    if not 36 <= len(data) <= 16 * 1024**2 or data[:4] != b"MSCF":
        raise ValueError
    count, flags = struct.unpack_from("<HH", data, 28)
    if flags & 3 or not 1 <= count <= 4096 or int.from_bytes(data[8:12], "little") != len(data):
        raise ValueError
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "input.cab").write_bytes(data)
        proc = subprocess.run([CAB, "-s", "-l", "input.cab"], cwd=work, capture_output=True,
                              check=True, text=True, timeout=8, env={"LC_ALL": "C"})
    entries = re.findall(r"^ *(\d+) \| [^|\n]+ \| (.+)$", proc.stdout, re.M)
    if len(entries) != count or proc.stderr or any(not name.isprintable() for _, name in entries):
        raise ValueError
    return "\n".join(f"{size} B | {name}" for size, name in entries)


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "list":
            raise ValueError
        print(catalog(Path(source)))
    except (ValueError, OSError, subprocess.SubprocessError):
        sys.exit("Expected a single CAB up to 16 MiB, 1-4096 entries, and the reviewed CrossOver build")
