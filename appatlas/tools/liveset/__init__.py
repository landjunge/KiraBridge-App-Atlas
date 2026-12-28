"""Offline summaries and tempo copies for Live 12 sets."""

from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"atlas-liveset": str(Path(__file__).with_name("live.py"))}}
FLAGS["atlas-liveset"] = set()
STRICT.add("atlas-liveset")
