import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


@unittest.skipUnless(sys.platform == "darwin", "requires Security.framework")
class CertificateFile(unittest.TestCase):
    def test_errors_do_not_quote_the_file_path(self):
        tool = Path(__file__).resolve().parents[1] / "appatlas/tools/native/certificate.js"
        with TemporaryDirectory() as folder:
            source = Path(folder) / "not a certificate.der"
            for reason in ("cannot read the file", "not a DER certificate"):
                result = subprocess.run([tool, "subject", str(source)], capture_output=True,
                                        text=True, timeout=30)
                self.assertEqual((result.returncode, result.stdout, result.stderr.strip()),
                                 (1, "", reason))
                source.write_text("invalid")
