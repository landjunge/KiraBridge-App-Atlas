"""Create small original test texts and navigation expectations for Apple Books."""
import json
from pathlib import Path

folder = Path("cards/macos/books")
folder.mkdir(exist_ok=True)
de = "Deutschen Text als EPUB für Bücher speichern"
action = {"id": "create", "capability": "books.create", "effect": "write",
          "on_existing": "fail", "title": de,
          "intents": {"de": [de], "en": ["save German text as an EPUB for Books"]},
          "params": {"source": {"type": "input_file", "kind": "file"},
                     "book_title": {"type": "text"}, "target": {"type": "output_file", "kind": "file"}},
          "routes": [{"id": "cli", "kind": "cli", "tool": "books-epub", "stdout": "{target}",
                      "args": ["create", "{source}", "{book_title}"]}]}
cases = []
for title in ("Öl & Wasser", "Ein <Test>", "Zwei Wege", "Die Fähre", "Notiz 5"):
    lines = [title, "Das Boot liegt am Steg.", "A < B & B > C"]
    cases.append({"files": {"Text.txt": "\n\n".join(lines), "keep": "control"},
                  "values": {"source": "Text.txt", "target": "Buch.epub", "book_title": title},
                  "expect": [{"file": "Buch.epub", "is": "epub_book", "title": title,
                              "paragraphs": lines}]})
negative = {"files": {"Text.txt": " ", "keep": "control"}, "values": cases[0]["values"],
            "expect": [{"file": "Buch.epub", "is": "absent"}], "refused": True}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.ibooksx.epub", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.iBooksX", "name": "Books"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": [action],
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Books CFBundleDocumentTypes and EPUB 3"]}}
plan = {"create": {"positive": cases, "negative": negative}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
