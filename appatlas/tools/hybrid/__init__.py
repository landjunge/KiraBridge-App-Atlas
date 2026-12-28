"""Read installed Hybrid parameter values."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"hybrid-info": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["hybrid-info"] = set()
STRICT.add("hybrid-info")
