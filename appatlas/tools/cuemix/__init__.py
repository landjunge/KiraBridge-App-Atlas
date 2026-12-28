"""Read the CueMix FX layout."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"cuemix-layout": str(Path(__file__).with_name("layout.py"))}}
FLAGS["cuemix-layout"] = set()
STRICT.add("cuemix-layout")
