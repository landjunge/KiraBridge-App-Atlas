"""Read iTerm built-in color presets."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"iterm-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["iterm-index"] = set()
STRICT.add("iterm-index")
