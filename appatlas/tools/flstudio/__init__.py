"""Read a local FL Studio project header."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"flp-header": str(Path(__file__).with_name("header.py"))}}
FLAGS["flp-header"] = set()
STRICT.add("flp-header")
