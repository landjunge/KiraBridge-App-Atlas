"""Render basic Markdown."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"qlmarkdown-render": str(Path(__file__).with_name("index.py"))}}
FLAGS["qlmarkdown-render"] = set()
STRICT.add("qlmarkdown-render")
