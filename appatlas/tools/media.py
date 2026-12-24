"""Image, audio and speech tools.

`sips` is deliberately missing: `-j file` runs JavaScript, so registering it would let any card
execute code. Its card folder stays unreleased until the core can restrict arguments per tool.
"""

TOOLS = {"macos": {name: f"/usr/bin/{name}"
                   for name in ("afconvert", "afinfo", "iconutil", "say", "tiffutil")}}
