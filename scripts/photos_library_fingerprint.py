"""One digest over a Photos library's originals, to show that tests left it alone.

Uses only each file's relative path, size and modification time. Prints no names and reads no
picture. Photos' own databases are left out: macOS services rewrite them on their own.
"""

import hashlib
import sys
from pathlib import Path

DEFAULT = Path.home() / "Pictures/Photos Library.photoslibrary"


def fingerprint(library):
    root = Path(library) / "originals"
    rows = []
    for path in root.rglob("*"):
        if path.is_file():
            info = path.stat()
            rows.append(f"{path.relative_to(root)}\0{info.st_size}\0{info.st_mtime_ns}")
    if not rows:  # no access or wrong path must not look like "unchanged"
        raise SystemExit(f"no originals readable under {root}")
    return len(rows), hashlib.sha256("\n".join(sorted(rows)).encode()).hexdigest()


if __name__ == "__main__":
    print(*fingerprint(sys.argv[1] if len(sys.argv) > 1 else DEFAULT))
