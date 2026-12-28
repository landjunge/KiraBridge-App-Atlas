"""Read Waves OVox parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"ovox-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["ovox-scale"] = set()
STRICT.add("ovox-scale")
