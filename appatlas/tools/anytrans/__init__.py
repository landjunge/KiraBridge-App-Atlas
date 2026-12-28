"""Restrict the bundled converter to a local WAV input and a new PCM output."""
from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"anytrans-wav": "/Applications/AnyTrans.app/Contents/Resources/ffmpeg"}}
FLAGS["anytrans-wav"] = {"-nostdin", "-n", "-v", "-protocol_whitelist", "-f", "-i", "-map",
                         "-map_metadata", "-1", "-ac", "-ar", "-c:a"}
STRICT.update(TOOLS["macos"])
