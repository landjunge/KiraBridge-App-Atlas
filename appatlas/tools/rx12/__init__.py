"""Read iZotope RX 12 Audio Editor preset structure."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"rx12-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["rx12-index"] = set()
STRICT.add("rx12-index")
