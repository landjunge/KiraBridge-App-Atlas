"""Fixed offline host. No microphone, speaker or MIDI device is opened."""

from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"atlas-a2m": str(Path(__file__).with_name("a2m.swift"))}}
FLAGS["atlas-a2m"] = set()
STRICT.add("atlas-a2m")
