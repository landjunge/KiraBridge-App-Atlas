import unittest
from pathlib import Path
from unittest.mock import patch

from appatlas.tools.beatunes import report


class WaveReport(unittest.TestCase):
    @patch.object(report.subprocess, "run")
    def test_require_wave_file_before_java(self, run):
        for path in (Path(__file__), Path(__file__).parent):
            with self.assertRaises(ValueError):
                report.report(path)
        run.assert_not_called()
