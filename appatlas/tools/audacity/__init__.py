"""Offline diagnostic commands only."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"audacity-check": str(Path(__file__).with_name("check.pl"))}}
FLAGS["audacity-check"] = set()
STRICT.add("audacity-check")
