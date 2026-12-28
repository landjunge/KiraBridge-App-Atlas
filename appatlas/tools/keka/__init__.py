"""Read Keka XZ streams."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"keka-xz": str(Path(__file__).with_name("index.py"))}}
FLAGS["keka-xz"] = set()
STRICT.add("keka-xz")
