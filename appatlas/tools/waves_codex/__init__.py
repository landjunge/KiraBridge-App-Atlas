"""Read Waves CODEX parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"codex-parameter": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["codex-parameter"] = set()
STRICT.add("codex-parameter")
