"""Read exported Hype containers."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"hype-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["hype-index"] = set()
STRICT.add("hype-index")
