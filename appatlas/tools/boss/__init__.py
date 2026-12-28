"""Prepare offline BOSS RC audio with the bundled macOS converter."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"boss-wave": str(Path(__file__).with_name("prepare.py"))}}
FLAGS["boss-wave"] = set()
STRICT.add("boss-wave")
