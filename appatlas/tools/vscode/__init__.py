"""Use the file search binary shipped in Visual Studio Code."""
from ...flags import FLAGS, STRICT

BIN = "/Applications/Visual Studio Code.app/Contents/Resources/app/node_modules.asar.unpacked/@vscode/ripgrep-universal/bin/darwin-x64/rg"
TOOLS = {"macos": {"vscode-search": BIN}}
FLAGS["vscode-search"] = {"--no-config", "-n", "-F", "-e"}
STRICT.update(TOOLS["macos"])
