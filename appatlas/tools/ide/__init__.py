"""Use the file search binary shipped in Antigravity IDE."""
from ...flags import FLAGS, STRICT

BIN = "/Applications/Antigravity IDE.app/Contents/Resources/app/node_modules/@vscode/ripgrep/bin/rg"
TOOLS = {"macos": {"ide-search": BIN}}
FLAGS["ide-search"] = {"--no-config", "-n", "-F", "-e"}
STRICT.update(TOOLS["macos"])
