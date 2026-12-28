"""Read iMazing profile manifest summaries."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"imazing-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["imazing-index"] = set()
STRICT.add("imazing-index")
