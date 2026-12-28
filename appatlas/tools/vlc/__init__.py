"""Read duration with VLC."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"vlc-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["vlc-index"] = set()
STRICT.add("vlc-index")
