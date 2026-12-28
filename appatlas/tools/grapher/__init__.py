"""Read installed Grapher templates."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"grapher-form": str(Path(__file__).with_name("form.py"))}}
FLAGS["grapher-form"] = set()
STRICT.add("grapher-form")
