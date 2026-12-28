"""Use reviewed scripts shipped with Boop in a fresh JS context."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"boop-text": str(Path(__file__).with_name("transform.js"))}}
FLAGS["boop-text"] = set()
STRICT.add("boop-text")
