"""Prepare PNGs using installed CapCut template formats."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"capcut-crop": str(Path(__file__).with_name("crop.py"))}}
FLAGS["capcut-crop"] = set()
STRICT.add("capcut-crop")
