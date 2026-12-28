import tempfile
import unittest
from pathlib import Path

from appatlas.oracles.epub import book
from appatlas.tools.books import book as writer


class Books(unittest.TestCase):
    def test_literal_markup_and_navigation(self):
        with tempfile.TemporaryDirectory() as root:
            src = Path(root) / "in.txt"
            src.write_text("<script> & Test", encoding="utf-8")
            dest = Path(root) / "out.epub"
            dest.write_bytes(writer.create(src, "Öl & Wasser"))
            self.assertTrue(book(dest, {"title": "Öl & Wasser", "paragraphs": ["<script> & Test"]}, root))
            src.write_bytes(b"bad\x00")
            with self.assertRaises(ValueError):
                writer.create(src, "Test")
