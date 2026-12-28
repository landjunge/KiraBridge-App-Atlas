"""Use the system paragraph filter directly on text."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"automator-filter": str(Path(__file__).with_name("filter.js"))}}
FLAGS["automator-filter"] = set()
STRICT.add("automator-filter")
