import unittest

from appatlas import package, pathway
from scripts.image_events_files import ACTIONS, ROOT, source


class ImageFilesTests(unittest.TestCase):
    def test_published_routes_use_the_original_plans_and_a_new_file(self):
        card, plans = source()
        folder = ROOT / "dist/macos"
        item = package.read(folder / "macos.com.apple.imageevents.files-1.kbcard")
        self.assertEqual(card, item["card"])
        self.assertEqual(set(ACTIONS), set(plans))
        self.assertEqual(12, len(plans))
        existing = package.read(folder / "macos.com.apple.imageevents-1.kbcard")
        cards = pathway.find_app([existing, item], "Image Events")
        self.assertEqual(2, len(cards))
        for key, names in ACTIONS.items():
            for intent in names:
                found, action = pathway.find_action(cards, intent)
                self.assertIs(item, found)
                self.assertEqual(key, action["id"])
                self.assertEqual("fail", action["on_existing"])
                self.assertEqual("sips", action["routes"][0]["tool"])
        self.assertIs(existing, pathway.find_action(cards, "get.image.dimensions")[0])
