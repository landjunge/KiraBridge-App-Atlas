"""Read Waves Element parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"element-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["element-scale"] = set()
STRICT.add("element-scale")
