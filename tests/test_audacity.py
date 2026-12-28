import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from appatlas.tools.audacity import TOOLS


@unittest.skipUnless(shutil.which("perl") and Path("/bin/sh").exists(), "POSIX Perl")
class Diagnostics(unittest.TestCase):
    def run_fixture(self, mode, body):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            fixture = folder / "Audacity 4"
            fixture.write_text("#!/bin/sh\n" + body)
            fixture.chmod(0o700)
            source = Path(TOOLS["macos"]["audacity-check"]).read_text()
            script = folder / "check.pl"
            script.write_text(source.replace("/Applications/Audacity 4.app/Contents/MacOS/audacity",
                                             str(fixture)))
            return subprocess.run(["perl", script, mode], capture_output=True, text=True, timeout=16, check=False)

    def test_require_nyquist_evidence(self):
        self.assertNotEqual(self.run_fixture("nyquist", "echo initializing >&2").returncode, 0)
        body = ('test "$1" = --plugin-registration-self-test || exit 1\n'
                'echo "SUCCESS: Found nyquist.lsp at /fixture" >&2')
        result = self.run_fixture("nyquist", body)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Nyquist initialization passed\n")

    def test_no_registration(self):
        result = self.run_fixture("--register-audio-plugin", "echo unexpected")
        self.assertIn("Unsupported diagnostic", result.stderr)
        self.assertNotEqual(result.returncode, 0)

    def test_version(self):
        body = 'test "$1" = --long-version || exit 1\necho "Audacity4 Build: 42"'
        self.assertEqual(self.run_fixture("version", body).stdout, "Audacity4 Build: 42\n")
        self.assertNotEqual(self.run_fixture("version", body + "\nexit 1").returncode, 0)
