"""Read MovieMator Video Editor MLT structure."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"moviemator-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["moviemator-index"] = set()
STRICT.add("moviemator-index")
