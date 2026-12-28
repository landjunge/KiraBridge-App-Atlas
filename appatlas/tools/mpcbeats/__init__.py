"""Read MPC Beats controller mappings."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"mpcbeats-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["mpcbeats-index"] = set()
STRICT.add("mpcbeats-index")
