import tempfile
import unittest
import wave
from pathlib import Path

from appatlas.tools.boss import prepare


class Boss(unittest.TestCase):
    def test_24_bit_boundary(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "Loop.wav"
            for frames, code in ((2204, "short"), (2205, "ready")):
                with wave.open(str(path), "wb") as w:
                    w.setparams((2, 3, 44100, 0, "NONE", ""))
                    w.writeframes(bytes(frames * 6))
                self.assertIn(f"RC={code} ".encode(), prepare.prepare("check", path))
            path.write_bytes(path.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                prepare.header(path)
