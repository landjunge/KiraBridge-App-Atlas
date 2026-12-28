"""Read iControls mappings."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"icontrols-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["icontrols-index"] = set()
STRICT.add("icontrols-index")
