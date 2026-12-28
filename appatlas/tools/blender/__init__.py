"""Generate new solids with the installed Blender in offline background mode."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"blender-solid": str(Path(__file__).with_name("export.py"))}}
FLAGS["blender-solid"] = set()
STRICT.add("blender-solid")
