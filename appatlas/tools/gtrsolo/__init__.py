"""Read Waves GTRSolo 3.5 parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"gtrsolo-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["gtrsolo-scale"] = set()
STRICT.add("gtrsolo-scale")
