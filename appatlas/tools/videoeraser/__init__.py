"""Read installed VideoEraser effect and motion entries."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"videoeraser-info": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["videoeraser-info"] = set()
STRICT.add("videoeraser-info")
