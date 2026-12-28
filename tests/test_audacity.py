import unittest
from unittest.mock import patch

from appatlas.tools.audacity import check


class Diagnostics(unittest.TestCase):
    @patch.object(check.subprocess, "run")
    def test_require_nyquist_evidence(self, run):
        run.return_value.stderr = "initializing"
        with self.assertRaises(ValueError):
            check.report("nyquist")
        run.return_value.stderr = "SUCCESS: Found nyquist.lsp at /fixture"
        self.assertEqual(check.report("nyquist"), "Nyquist initialization passed")
        self.assertEqual(run.call_args.args[0], [check.APP, "--plugin-registration-self-test"])

    @patch.object(check.subprocess, "run")
    def test_no_registration(self, run):
        with self.assertRaises(KeyError):
            check.report("--register-audio-plugin")
        run.assert_not_called()
