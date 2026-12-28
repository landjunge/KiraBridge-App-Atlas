import unittest
from unittest.mock import Mock, patch

from appatlas.apps.mail import Mail, ref


class DraftCleanup(unittest.TestCase):
    def setUp(self):
        self.mail = Mail.__new__(Mail)
        self.mail.signatures = []
        self.mail.drafts = {"42": {"probe", "changed"}}
        self.mail.read = Mock()
        self.mail.started = True

    @patch("appatlas.apps.mail.jxa.call")
    def test_only_own_draft_is_closed_and_verified(self, invoke):
        self.mail.read.side_effect = ["changed", False]
        self.mail.exists = Mock(side_effect=[True, False])
        invoke.return_value = {"ok": True}
        self.mail.cleanup()
        invoke.assert_called_once_with(self.mail.bundle, "command.close", {
            "direct": {"$object": ref("outgoing message", "42")},
            "arguments": {"saving": "no"}})
        self.assertEqual(self.mail.exists.call_count, 2)

    @patch("appatlas.apps.mail.jxa.call")
    def test_leave_visible_or_foreign_draft_open(self, invoke):
        self.mail.exists = Mock(return_value=True)
        for values in (["probe", True], ["other"], ["probe", None]):
            self.mail.read.side_effect = values
            with self.assertRaises(RuntimeError):
                self.mail.cleanup()
        invoke.assert_not_called()

    @patch("appatlas.apps.mail.jxa.call", return_value={"ok": False, "value": None})
    def test_error_is_not_absence(self, invoke):
        with self.assertRaises(RuntimeError):
            self.mail.cleanup()
