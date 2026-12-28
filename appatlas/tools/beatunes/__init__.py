"""Use the audio reader shipped with beaTunes 5."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"beatunes-report": str(Path(__file__).with_name("run.pl"))}}
FLAGS["beatunes-report"] = set()
STRICT.add("beatunes-report")
