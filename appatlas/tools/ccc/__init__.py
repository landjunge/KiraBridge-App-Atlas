"""Report local file sizes via Carbon Copy Cloner."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"ccc-details": str(Path(__file__).with_name("details.py"))}}
FLAGS["ccc-details"] = set()
STRICT.add("ccc-details")
