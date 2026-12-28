"""Read IDLE syntax diagnostics."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"idle-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["idle-index"] = set()
STRICT.add("idle-index")
