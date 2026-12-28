"""Read LyricsX timestamp order."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"lyricsx-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["lyricsx-index"] = set()
STRICT.add("lyricsx-index")
