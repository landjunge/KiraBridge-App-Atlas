"""Read Mylio XMP field presence."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"mylio-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["mylio-index"] = set()
STRICT.add("mylio-index")
