"""Read Waves CR8 Sampler parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"cr8-parameter": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["cr8-parameter"] = set()
STRICT.add("cr8-parameter")
