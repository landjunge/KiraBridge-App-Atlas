"""Shortcuts: translation and guard. No app is called."""

import unittest
from unittest import mock

from appatlas import jxa
from appatlas.apps.shortcuts import Shortcuts

APP = Shortcuts.app_id


class Folders(unittest.TestCase):
    def test_folders_are_addressed_by_name(self):
        self.assertEqual(jxa.translate(APP, {"command": "delete", "class": "folder"},
                                       {"object": "n"}),
                         ("delete", {"object": [{"class": "folder", "name": "n"}]}))
        self.assertEqual(jxa.translate(APP, {"command": "make", "class": "folder"},
                                       {"name": "n", "container": "c"}),
                         ("make", {"class": "folder", "properties": {"name": "n"},
                                   "at": [{"class": "folder", "name": "c"}]}))
        with self.assertRaises(jxa.Blocked):
            jxa.translate(APP, {"command": "run", "class": "folder"}, {"object": "n"})

    def test_only_folders_of_this_run_are_touched(self):
        provider = Shortcuts()
        own = provider.new_name()
        provider.guard({"object": own})
        provider.guard({"name": own, "container": provider.missing("folder")})
        with mock.patch.object(jxa, "call") as called:
            for values in ({"object": "Meine"}, {"name": "Meine"}, {"container": "Meine"}):
                with self.assertRaises(RuntimeError):
                    provider.guard(values)
            with self.assertRaises(RuntimeError):
                provider.call("delete", "Meine")
            called.assert_not_called()

    def test_nothing_runs(self):
        self.assertIn("run", Shortcuts.excluded)


class FolderVisibility(unittest.TestCase):
    @mock.patch("appatlas.apps.shortcuts.time.sleep")
    def test_only_a_stale_boolean_is_polled(self, sleep):
        from appatlas.apps.shortcuts import observed

        read = mock.Mock(side_effect=[False, True])
        self.assertTrue(observed(read, True))
        self.assertEqual(read.call_count, 2)
        read = mock.Mock(return_value=None)
        self.assertFalse(observed(read, False))
        read.assert_called_once_with()
        read = mock.Mock(return_value=True)
        self.assertFalse(observed(read, False))
        self.assertEqual(read.call_count, 4)

    @mock.patch("appatlas.apps.shortcuts.subprocess.run")
    def test_exact_folder_id_and_name(self, run):
        provider = Shortcuts()
        name = provider.new_name()
        identifier = "11111111-2222-4333-8444-555555555555"
        match, _ = provider.expected("folder", "id", name)
        run.return_value.stdout = f"{name} B ({identifier})\n"
        self.assertFalse(match(identifier))
        run.return_value.stdout += f"{name} ({identifier})\n"
        self.assertTrue(match(identifier))
        self.assertFalse(match("missing"))
        self.assertEqual(run.call_args.args[0],
                         ["/usr/bin/shortcuts", "list", "--folders", "--show-identifiers"])
        match, _ = provider.expected("folder", "name", name)
        self.assertTrue(match(name))
        self.assertFalse(match(name + " B"))
        with self.assertRaises(RuntimeError):
            provider.expected("folder", "id", "other")
        for prop in ("id", "name"):
            cmd, values = jxa.translate(APP, {"command": "get", "class": "folder",
                                               "property": prop}, {"object": name})
            self.assertEqual((cmd, values["property"]), ("get", prop))


if __name__ == "__main__":
    unittest.main()
