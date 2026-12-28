"""Read positions via the installed Chess engine."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"chess-board": str(Path(__file__).with_name("board.py"))}}
FLAGS["chess-board"] = set()
STRICT.add("chess-board")
