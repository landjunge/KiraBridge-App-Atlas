"""Read OrbStack CLI information."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"orbstack-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["orbstack-index"] = set()
STRICT.add("orbstack-index")
