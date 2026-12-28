#!/usr/bin/python3 -I
"""Fixed CLI entry point. No fallback to a configured or default store."""

import os
import re
import sys
from pathlib import Path

ROOT = Path("/Applications/Agent Authority.app/Contents/Resources")
ENGINE = ROOT / "Engine"
PYTHON = ROOT / "Runtime/bin/python3.12"
PRODUCERS = {"4allpass", "blockdesigner", "gnom-hub-v1", "kirabridge", "threaddesk", "tollgate"}


def arguments(args):
    if len(args) == 4 and args[0] == "report":
        command = ["inspect", "--source", "json-directory"]
    elif len(args) == 5 and args[0] == "workflow" and args[3] in PRODUCERS:
        command = ["workflow-inspect", "--source-tool", args[3]]
    else:
        raise ValueError
    path = Path(args[1])
    if (args[-1] not in {"json", "text", "html"} or not path.is_absolute()
            or not path.is_dir() or path.is_symlink()
            or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", args[2])):
        raise ValueError
    return command + ["--input", str(path), "--source-id", args[2], "--format", args[-1]]


if __name__ == "__main__":
    try:
        options = arguments(sys.argv[1:])
    except ValueError:
        sys.exit("Invalid report parameters")
    if PYTHON.resolve() != PYTHON or ENGINE.resolve() != ENGINE:
        sys.exit("Unexpected installation path")
    os.chdir(ENGINE)
    os.execv(PYTHON, [str(PYTHON), "-IBS", "-c",
                      "import sys; sys.path.insert(0,'/Applications/Agent Authority.app/Contents/"
                      "Resources/Engine'); from agent_authority.cli import main; sys.exit(main())",
                      *options])
