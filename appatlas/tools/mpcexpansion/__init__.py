"""Read MPC Expansion Builder expansion metadata."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"mpcexpansion-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["mpcexpansion-index"] = set()
STRICT.add("mpcexpansion-index")
