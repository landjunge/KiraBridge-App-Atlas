"""Test four parameters on a private EZmix audio unit."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"ezmix-check": str(Path(__file__).with_name("check.py"))}}
FLAGS["ezmix-check"] = set()
STRICT.add("ezmix-check")
