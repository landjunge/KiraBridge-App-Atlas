import gzip
import tempfile
import unittest
from pathlib import Path

from appatlas.tools.liveset.live import convert


class LiveSet(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "copy.als"
        self.xml = (b'<Ableton MinorVersion="12.0_12049"><LiveSet><Tracks/><Scenes/>'
                    b'<MainTrack><DeviceChain><Mixer><Tempo><Manual Value="120" />'
                    b'</Tempo></Mixer></DeviceChain></MainTrack></LiveSet></Ableton>')

    def test_refuse_ambiguous_or_untrusted_metadata(self):
        for xml in (self.xml.replace(b"</Tempo>", b'<Manual Value="123" /></Tempo>'),
                    b"<!DOCTYPE Ableton>" + self.xml, self.xml.replace(b"12.0_", b"11.0_")):
            self.path.write_bytes(gzip.compress(xml))
            with self.assertRaises(ValueError):
                convert(["summary", self.path])

    def test_tempo_range(self):
        self.path.write_bytes(gzip.compress(self.xml))
        for value in ("19", "1000", "nan", "-120", "1e2"):
            with self.assertRaises(ValueError):
                convert(["tempo", self.path, value])
        self.assertEqual(gzip.decompress(convert(["tempo", self.path, "97"])),
                         self.xml.replace(b'"120"', b'"97"'))
        self.assertEqual(gzip.decompress(self.path.read_bytes()), self.xml)
