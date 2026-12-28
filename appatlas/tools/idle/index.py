#!/usr/bin/python3 -I
"""Check a bounded UTF-8 module without importing or executing it."""
import ast
import io
import sys
import tabnanny
import tokenize
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(131073)
    if len(raw) > 131072 or b"\0" in raw:
        raise ValueError
    text = raw.decode("utf-8-sig")
    encoding = tokenize.detect_encoding(io.BytesIO(raw).readline)[0]
    if encoding not in ("utf-8", "utf-8-sig"):
        raise ValueError
    try:
        tree = ast.parse(text, feature_version=8)
        compile(tree, "<module>", "exec", dont_inherit=True)
        tabnanny.process_tokens(tokenize.generate_tokens(io.StringIO(text).readline))
    except SyntaxError as exc:
        return f"{type(exc).__name__} line {exc.lineno}"
    except tabnanny.NannyNag as exc:
        return f"Ambiguous indentation line {exc.get_lineno()}"
    return "OK"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, OSError, RecursionError, SyntaxError, tokenize.TokenError):
        sys.exit("expected a UTF-8 Python module up to 128 KiB")
