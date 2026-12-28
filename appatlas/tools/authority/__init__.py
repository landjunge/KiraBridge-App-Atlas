"""Use the installed observer engine only with a caller-selected data directory."""

from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"atlas-authority": str(Path(__file__).with_name("report.py"))}}
FLAGS["atlas-authority"] = set()
STRICT.add("atlas-authority")
