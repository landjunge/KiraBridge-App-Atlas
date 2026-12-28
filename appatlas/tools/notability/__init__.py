"""Read Notability archive counts."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"notability-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["notability-index"] = set()
STRICT.add("notability-index")
