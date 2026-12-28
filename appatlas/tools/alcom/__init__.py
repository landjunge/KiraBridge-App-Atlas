"""Read-only project metadata via the locally tested vrc-get version."""

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"vrc-get": "/usr/local/Cellar/vrc-get/1.9.2/bin/vrc-get"}}
FLAGS["vrc-get"] = {"--project", "--json-format"}
STRICT.add("vrc-get")
