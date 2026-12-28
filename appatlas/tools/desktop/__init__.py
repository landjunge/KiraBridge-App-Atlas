"""Summarize a patch with GitHub Desktop Git."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"desktop-patch": str(Path(__file__).with_name("stats.py"))}}
FLAGS["desktop-patch"] = set()
STRICT.add("desktop-patch")
