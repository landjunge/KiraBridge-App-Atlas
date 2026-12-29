"""Read declared VMware sparse disk capacity."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"vmware-index": str(Path(__file__).with_name("index.py"))}}
FLAGS["vmware-index"] = set()
STRICT.add("vmware-index")
