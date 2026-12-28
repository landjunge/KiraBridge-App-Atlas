"""Read Waves Grand Rhapsody parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"rhapsody-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["rhapsody-scale"] = set()
STRICT.add("rhapsody-scale")
