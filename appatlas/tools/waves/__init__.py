"""Read Waves V15 parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"waves-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["waves-scale"] = set()
STRICT.add("waves-scale")
