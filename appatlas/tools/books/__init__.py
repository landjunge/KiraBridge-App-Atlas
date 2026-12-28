"""Prepare a local EPUB without opening a synced Books library."""
from pathlib import Path

from ...flags import FLAGS, STRICT

TOOLS = {"macos": {"books-epub": str(Path(__file__).with_name("book.py"))}}
FLAGS["books-epub"] = set()
STRICT.add("books-epub")
