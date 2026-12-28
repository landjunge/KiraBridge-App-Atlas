"""Read Motion Designer video clip durations."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"motiondesigner-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["motiondesigner-index"] = set()
STRICT.add("motiondesigner-index")
