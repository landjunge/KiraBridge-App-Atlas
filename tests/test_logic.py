"""The Logic project reader on folders made here. No Logic, no real project."""

import plistlib
import tempfile
import unittest
from pathlib import Path

from appatlas import logic

GOOD = {"BeatsPerMinute": 70.0, "SongKey": "C", "SongGenderKey": "major",
        "SongSignatureNumerator": 4, "SongSignatureDenominator": 4, "NumberOfTracks": 3,
        "SampleRate": 44100}


class LogicProjectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def project(self, data, name="a", alternatives=("000",)):
        path = self.root / f"{name}.logicx"
        for number in alternatives:
            (path / "Alternatives" / number).mkdir(parents=True)
            body = data if isinstance(data, bytes) else plistlib.dumps(data)
            (path / "Alternatives" / number / "MetaData.plist").write_bytes(body)
        return path

    def run_op(self, operation, path):
        route = {"adapter": "macos.logic", "operation": operation,
                 "params": {"project": "{project}"}}
        return logic.run(route, {"project": str(path)})

    def test_values(self):
        path = self.project(GOOD)
        for operation, expected in (("tempo", 70.0), ("track_count", 3), ("sample_rate", 44100),
                                    ("key", {"key": "C", "mode": "major"}),
                                    ("time_signature", {"numerator": 4, "denominator": 4})):
            reply = self.run_op(operation, path)
            self.assertEqual((True, expected), (reply["accepted"], reply["value"]), operation)

    def test_absent_and_wrong_values_are_refused_not_guessed(self):
        for number, data in enumerate((
                {}, {"BeatsPerMinute": "70"}, {"BeatsPerMinute": True},
                {"BeatsPerMinute": float("nan")}, b"not a plist", plistlib.dumps([1]))):
            path = self.project(data, f"bad{number}")
            self.assertFalse(self.run_op("tempo", path)["accepted"], data)
        self.assertFalse(self.run_op("track_count", self.project({"NumberOfTracks": 0}, "z"))
                         ["accepted"])

    def test_only_an_unambiguous_project_folder_is_read(self):
        plain = self.root / "folder"
        plain.mkdir()
        two = self.project(GOOD, "two", ("000", "001"))
        for path in (plain, self.root / "none.logicx", two):
            self.assertFalse(self.run_op("tempo", path)["accepted"], path.name)

    def test_missing_files(self):
        there = self.root / "there.wav"
        there.write_bytes(b"x")
        path = self.project({**GOOD, "AudioFiles": [str(there), str(self.root / "gone.wav")],
                             "VideoFiles": ["clip.mov"],
                             "UnusedAudioFiles": [str(self.root / "unused.wav")]})
        self.assertEqual({"missing": [str(self.root / "gone.wav")], "unresolved": ["clip.mov"],
                          "checked": 2}, self.run_op("missing_files", path)["value"])
        bad = self.project({**GOOD, "AudioFiles": [1]}, "bad")
        self.assertFalse(self.run_op("missing_files", bad)["accepted"])

    def test_other_routes_are_not_run(self):
        with self.assertRaises(logic.Blocked):
            logic.run({"adapter": "macos.photos", "operation": "tempo", "params": {}}, {})
