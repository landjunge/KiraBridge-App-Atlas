"""Read MAMP PHP limits."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"mamp-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["mamp-index"] = set()
STRICT.add("mamp-index")
