"""Which code turns a route into an effect. A receipt is only worth as much as this stays equal."""

from functools import lru_cache
from pathlib import Path

from . import jxa
from .schema import digest

ROOT = Path(__file__).parent
FILES = {"cli": ("runners.py", "flags.py", "tools/*.py"),
         "apple_event": ("runners.py", "jxa.py", "apps/*.py")}


@lru_cache(maxsize=None)
def fingerprint(kind):
    """Atlas' own execution files, plus the shared adapter library for Apple events."""
    files = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n"))
             for pattern in FILES.get(kind, ("runners.py",)) for p in sorted(ROOT.glob(pattern))}
    if kind == "apple_event":
        files["shared"] = jxa.fingerprint()
    return digest(files)
