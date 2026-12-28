"""Search djay controller profiles."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"djay-mapping": str(Path(__file__).with_name("mapping.py"))}}
FLAGS["djay-mapping"] = set()
STRICT.add("djay-mapping")
