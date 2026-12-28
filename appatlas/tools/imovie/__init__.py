"""Read iMovie Motion template settings."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"imovie-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["imovie-index"] = set()
STRICT.add("imovie-index")
