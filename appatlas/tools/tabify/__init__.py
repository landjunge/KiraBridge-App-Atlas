"""Convert leading indentation in UTF-8 files."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"tabify-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["tabify-index"] = set()
STRICT.add("tabify-index")
