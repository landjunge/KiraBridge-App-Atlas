import plistlib
import tempfile
import unittest
from pathlib import Path

from appatlas import discover, inventory


class AudioUnits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = Path(tmp.name) / "Test.app"
        self.path = self.app / "Contents/PlugIns/Test.appex/Contents/Info.plist"
        self.path.parent.mkdir(parents=True)
        (self.app / "Contents/Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "x"}))

    def inspect(self, components, point="com.apple.AudioUnit-UI"):
        self.path.write_bytes(plistlib.dumps({"NSExtension": {
            "NSExtensionPointIdentifier": point,
            "NSExtensionAttributes": {"AudioComponents": components}}}))
        app, parts, gaps = discover.macos_app(self.app)
        return inventory.merge(app, parts), gaps

    def test_distinct_codes(self):
        listing, gaps = self.inspect([dict(type="aumi", subtype=s, manufacturer="Unit")
                                     for s in ["Abc ", "abc "]])
        self.assertNotIn(discover.NO_INTERFACE, gaps)
        self.assertEqual(inventory.coverage(listing)["open"], 2)
        self.assertEqual(listing["functions"][0]["id"], "au.host.61756d69.41626320.556e6974")

    def test_bad_declaration(self):
        listing, gaps = self.inspect([{}, 3], "com.apple.AudioUnit")
        self.assertIn(discover.NO_INTERFACE, gaps)
        self.assertTrue(any("invalid AudioComponent" in g for g in gaps))
        self.assertFalse(listing["functions"])

    def test_unrelated(self):
        listing, gaps = self.inspect([], "other")
        self.assertIn(discover.NO_INTERFACE, gaps)
        self.assertFalse(listing["sources"])

    def test_xcode_commands_are_distinct_and_not_proven(self):
        definitions = [{"XCSourceEditorCommandName": "Align",
                        "XCSourceEditorCommandIdentifier": key} for key in ["one", "two"]]
        self.path.write_bytes(plistlib.dumps({"CFBundleIdentifier": "example.commands",
            "NSExtension": {"NSExtensionPointIdentifier": "com.apple.dt.Xcode.extension.source-editor",
                            "NSExtensionAttributes": {"XCSourceEditorCommandDefinitions": definitions}}}))
        app, parts, gaps = discover.macos_app(self.app)
        listing = inventory.merge(app, parts)
        self.assertEqual(inventory.coverage(listing)["open"], 2)
        self.assertEqual({f["detail"] for f in listing["functions"]}, {"one", "two"})
        self.assertTrue(any("unverified" in g for g in gaps))

    def test_photo_and_browser_hosts(self):
        for point in ["com.apple.photo-editing", "com.apple.Safari.web-extension"]:
            self.path.write_bytes(plistlib.dumps({"CFBundleIdentifier": "example.extension",
                "NSExtension": {"NSExtensionPointIdentifier": point}}))
            app, parts, gaps = discover.macos_app(self.app)
            self.assertEqual(inventory.coverage(inventory.merge(app, parts))["open"], 1)
            self.assertTrue(any("unverified" in g for g in gaps))
