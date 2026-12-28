"""Read Waves PRS Supermodels parameter ranges."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"prssupermodels-scale": str(Path(__file__).with_name("parameter.py"))}}
FLAGS["prssupermodels-scale"] = set()
STRICT.add("prssupermodels-scale")
