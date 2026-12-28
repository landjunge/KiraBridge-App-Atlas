"""Read KieselWesen graph exports."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"kiesel-graph": str(Path(__file__).with_name("index.py"))}}
FLAGS["kiesel-graph"] = set()
STRICT.add("kiesel-graph")
