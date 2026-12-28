"""Read Shapr3D archive counts."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"shapr3d-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["shapr3d-index"] = set()
STRICT.add("shapr3d-index")
