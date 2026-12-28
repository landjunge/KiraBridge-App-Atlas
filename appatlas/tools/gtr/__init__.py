"""Read Waves GTR 3.5 parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"gtr-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["gtr-scale"] = set()
STRICT.add("gtr-scale")
