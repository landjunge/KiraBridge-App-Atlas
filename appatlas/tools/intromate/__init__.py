"""Read IntroMate video clip durations."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"intromate-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["intromate-index"] = set()
STRICT.add("intromate-index")
