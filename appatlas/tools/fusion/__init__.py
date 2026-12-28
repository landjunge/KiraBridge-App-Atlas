"""Inspect local Fusion design archives without starting the cloud client."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"fusion-report": str(Path(__file__).with_name("report.py"))}}
FLAGS["fusion-report"] = set()
STRICT.add("fusion-report")
