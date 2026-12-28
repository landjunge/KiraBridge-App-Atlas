"""Use the file search binary shipped in Cursor."""
from ...flags import FLAGS, STRICT

BIN = "/Applications/Cursor.app/Contents/Resources/app/node_modules/@vscode/ripgrep/bin/rg"
TOOLS = {"macos": {"cursor-search": BIN}}
FLAGS["cursor-search"] = {"--no-config", "-n", "-F", "-e"}
STRICT.update(TOOLS["macos"])
