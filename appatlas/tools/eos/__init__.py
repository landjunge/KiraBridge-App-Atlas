"""Report ETC Eos offline fixture defaults."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"eos-default": str(Path(__file__).with_name("feature.py"))}}
FLAGS["eos-default"] = set()
STRICT.add("eos-default")
