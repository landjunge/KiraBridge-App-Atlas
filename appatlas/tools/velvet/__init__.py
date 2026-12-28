"""Read installed Velvet parameter values."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"velvet-info": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["velvet-info"] = set()
STRICT.add("velvet-info")
