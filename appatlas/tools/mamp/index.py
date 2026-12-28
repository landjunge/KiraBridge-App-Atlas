#!/usr/bin/python3 -I
"""Report explicit global PHP byte limits without loading configuration."""
import re
import sys
from pathlib import Path


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576 or b"\0" in raw or source.suffix.lower() != ".ini":
        raise ValueError
    names = ("upload_max_filesize", "post_max_size", "memory_limit")
    values = {}
    for row in raw.decode("utf-8-sig").splitlines():
        row = row.strip()
        if row.startswith("[") and re.match(r"\[\s*(PATH|HOST)\s*=", row, re.IGNORECASE):
            raise ValueError
        key, sep, rhs = row.partition("=")
        key = key.strip()
        if key not in names:
            continue
        token = rhs.partition(";")[0].strip()
        match = re.fullmatch(r"([1-9][0-9]{0,8})([KMGkmg]?)", token)
        if not sep or not match or key in values:
            raise ValueError
        values[key] = int(match[1]) * 1024 ** " KMG".index(match[2].upper() or " ")
    upload, post, memory = (values[key] for key in names)
    relation = "below" if post < upload else "equal" if post == upload else "above"
    return f"bytes: upload={upload} post={post} memory={memory} post_vs_upload={relation}"


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(inspect_index(Path(sys.argv[2])))
    except (ValueError, KeyError, OSError):
        sys.exit("expected unique positive global upload, POST and memory limits in UTF-8 php.ini")
