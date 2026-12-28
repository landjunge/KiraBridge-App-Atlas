"""Read Suspicious Package signature and component reports."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"spkg-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["spkg-index"] = set()
STRICT.add("spkg-index")
