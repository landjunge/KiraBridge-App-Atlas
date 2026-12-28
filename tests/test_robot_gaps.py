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
