"""Check Resolve LUT structure."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"resolve-lut": str(Path(__file__).with_name("cube.py"))}}
FLAGS["resolve-lut"] = set()
STRICT.add("resolve-lut")
