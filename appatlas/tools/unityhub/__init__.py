"""Verify the required Unity editor."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"unityhub-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["unityhub-index"] = set()
STRICT.add("unityhub-index")
