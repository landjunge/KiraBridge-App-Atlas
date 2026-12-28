#!/usr/bin/python3 -I
"""Return a single exclusion state. Never change backup settings."""
import os
import stat
import subprocess
import sys


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "inspect":
        return 2
    path = sys.argv[2]
    try:
        if not os.path.isabs(path) or not stat.S_ISREG(os.lstat(path).st_mode):
            return 2
        reply = subprocess.run(
            ["/usr/bin/tmutil", "isexcluded", path],
            env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
            capture_output=True, timeout=5, check=True,
        )
        state, _, name = reply.stdout.partition(b"]")
        if not name.endswith(b"\n") or not os.path.samefile(name.lstrip(b" ")[:-1], path):
            return 2
        if state not in (b"[Included", b"[Excluded"):
            return 2
        print(state[1:].decode("ascii"))
        return 0
    except (OSError, subprocess.SubprocessError):
        return 2


if __name__ == "__main__":
    sys.exit(main())
