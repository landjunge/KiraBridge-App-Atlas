#!/usr/bin/python3 -I
"""Run the installed Chess engine in force mode in a disposable directory."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ENGINE = "/System/Applications/Chess.app/Contents/Resources/sjeng.ChessEngine"


def position(source):
    with source.open("rb") as f:
        data = f.read(2049)
    moves = data.decode("ascii").split()
    if len(data) > 2048 or not 1 <= len(moves) <= 128:
        raise ValueError
    if not all(re.fullmatch("[a-h][1-8][a-h][1-8][qrbn]?", m) for m in moves):
        raise ValueError
    with tempfile.TemporaryDirectory() as work:
        result = subprocess.run([ENGINE], input="force\n" + "\n".join(moves) + "\nquit\n",
                                text=True, capture_output=True, timeout=6, cwd=work, check=True)
    if "Illegal" in result.stdout or result.stderr:
        raise ValueError
    rows = re.findall(r"^([1-8]) \|(.+)\|$", result.stdout, re.M)[-8:]
    if "".join(r for r, _ in rows) != "87654321":
        raise ValueError
    board = []
    for _, row in rows:
        cells = [c.strip() for c in row.split("|")]
        line = "".join(c[1:].lower() if c.startswith("*") else c or "." for c in cells)
        if len(cells) != 8 or not re.fullmatch("[KQRBNPkqrbnp.]{8}", line):
            raise ValueError
        board.append(line)
    return "\n".join(board)


if __name__ == "__main__":
    try:
        mode, source = sys.argv[1:]
        if mode != "position":
            raise ValueError
        print(position(Path(source)))
    except (ValueError, OSError, subprocess.SubprocessError):
        sys.exit("Expected 1 to 128 legal coordinate moves from the starting position, e.g. e2e4 e7e5")
