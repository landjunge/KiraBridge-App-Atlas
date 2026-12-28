"""Read selected GarageBand project metadata."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"band-info": str(Path(__file__).with_name("info.py"))}}
FLAGS["band-info"] = set()
STRICT.add("band-info")
