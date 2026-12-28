#!/usr/bin/python3 -I
"""Inspect exported HTML without following links or executing page code."""
import json
import sys
from html.parser import HTMLParser
from pathlib import Path


class Containers(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.rows = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        ident = values.get("id")
        if ident:
            if ident in self.ids:
                raise ValueError
            self.ids.add(ident)
        if tag == "div":
            row = None
            if "HYPE_document" in (values.get("class") or "").split():
                if not ident or "${" in ident:
                    raise ValueError
                row = {"id": ident, "scripts": []}
                self.rows.append(row)
            self.stack.append(row)
        if tag == "script" and values.get("src"):
            for row in reversed(self.stack):
                if row is not None:
                    row["scripts"].append(values["src"])
                    break

    def handle_endtag(self, tag):
        if tag == "div" and self.stack:
            self.stack.pop()


def inspect_index(source):
    with source.open("rb") as stream:
        raw = stream.read(2097153)
    if len(raw) > 2097152:
        raise ValueError
    page = Containers()
    page.feed(raw.decode("utf-8-sig"))
    page.close()
    if not page.rows or any(row is not None for row in page.stack):
        raise ValueError
    for row in page.rows:
        if len(row["scripts"]) != 1 or "${" in row["scripts"][0]:
            raise ValueError
    return page.rows


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "inspect":
            raise ValueError
        print(json.dumps(inspect_index(Path(sys.argv[2])), ensure_ascii=False))
    except (ValueError, OSError):
        sys.exit("expected UTF-8 Hype HTML with a unique ID and one external script per container")
