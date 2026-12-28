import unittest
from unittest.mock import patch

from appatlas.tools.blender import export


class Solid(unittest.TestCase):
    @patch.object(export.subprocess, "run")
    def test_only_bounded_numeric_dimensions(self, run):
        for args in (("open", "1"), ("box", "1", "2"), ("box", "1", "1", "1001"),
                     ("cylinder", "0", "1"), ("cylinder", "--python", "2")):
            with self.assertRaises(ValueError):
                export.export(*args)
        run.assert_not_called()
