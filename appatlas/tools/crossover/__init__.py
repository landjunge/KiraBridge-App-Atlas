"""List CAB contents using CrossOver."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"crossover-cab": str(Path(__file__).with_name("catalog.py"))}}
FLAGS["crossover-cab"] = set()
STRICT.add("crossover-cab")
