"""Read installed lesson durations."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"guide-time": str(Path(__file__).with_name("timeinfo.py"))}}
FLAGS["guide-time"] = set()
STRICT.add("guide-time")
