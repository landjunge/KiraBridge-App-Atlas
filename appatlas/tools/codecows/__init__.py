"""Search the installed CodeCows catalog."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"codecows-find": str(Path(__file__).with_name("find.py"))}}
FLAGS["codecows-find"] = set()
STRICT.add("codecows-find")
