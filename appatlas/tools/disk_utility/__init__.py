"""Report a local UDIF without mounting it."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"disk-image-info": str(Path(__file__).with_name("info.py"))}}
FLAGS["disk-image-info"] = set()
STRICT.add("disk-image-info")
