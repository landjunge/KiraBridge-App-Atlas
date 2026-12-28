import unittest

from appatlas.inventory import gaps_by_source


class Discovery(unittest.TestCase):
    def test_partial_matches_are_never_counted_as_proof(self):
        app = {"id": "com.apple.Notes"}
        listing = {"app": app, "functions": [
            {"id": "intent.createfolderlinkaction", "title": "CreateFolderLinkAction", "sources": ["intent"]},
            {"id": "get.note.id", "title": "get note.id", "sources": ["sdef"]},
            {"id": "intent.lock", "title": "LockNoteLinkAction", "sources": ["intent"]}]}
        card = {"app": app, "id": "notes", "actions": [{"id": "create_folder"}, {"id": "get.note.id"}]}
        other = {"app": {"id": "another"}, "id": "other", "actions": [{"id": "intent.lock"}]}
        rows = gaps_by_source(listing, [card, other])
        self.assertEqual(rows[0]["review"], ["notes/create_folder"])
        self.assertFalse(rows[0]["mapped"])
        self.assertEqual(rows[1]["mapped"], ["notes/get.note.id"])
        self.assertFalse(rows[2]["mapped"] or rows[2]["review"])

    def test_listing_folders_is_distinct_from_listing_their_notes(self):
        from appatlas import package, pathway
        from pathlib import Path
        folder = Path(__file__).resolve().parents[1] / "dist/macos"
        cards = [package.read(path) for path in folder.glob("macos.com.apple.notes*.kbcard")]
        for query, expected in (("Ordner auflisten", "folders"),
                                ("Notizen im Ordner auflisten", "list_folder"),
                                ("Ordner erstellen", "create_folder"),
                                ("leeren Ordner löschen", "delete_empty_folder")):
            self.assertEqual(pathway.find_action(cards, query)[1]["id"], expected)
