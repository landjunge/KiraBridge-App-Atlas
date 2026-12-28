"""Test four parameters on a private Heat Up 3 audio unit."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"heatup-check": str(Path(__file__).with_name("check.py"))}}
FLAGS["heatup-check"] = set()
STRICT.add("heatup-check")
