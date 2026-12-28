"""Read Waves StudioVerse Instruments parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"studioverse-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["studioverse-scale"] = set()
STRICT.add("studioverse-scale")
