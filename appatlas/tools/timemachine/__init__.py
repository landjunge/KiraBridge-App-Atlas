"""Read the Time Machine exclusion status of one local file."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"timemachine-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["timemachine-index"] = set()
STRICT.add("timemachine-index")
