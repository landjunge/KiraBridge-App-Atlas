import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from appatlas.tools.authority import report


class AuthorityCard(unittest.TestCase):
    def test_require_named_local_source(self):
        with tempfile.TemporaryDirectory() as root:
            for args in (["report", root, "--store", "text"],
                         ["report", root, "ok", "other"],
                         ["workflow", root, "ok", "unknown", "json"],
                         ["report", root, "ok", "text", "extra"]):
                with self.assertRaises(ValueError):
                    report.arguments(args)

    @unittest.skipUnless(report.PYTHON.is_file(), "needs the Agent Authority app")
    def test_no_trust_upgrade(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "evt.json"
            path.write_text(json.dumps(dict(schema_version="agent-authority-observation-v1",
                            source_id="fixture", id="evt", ordinal=1, kind="result",
                            reported_actor_type="fixture", task_key="hidden-key",
                            content="hidden-message", metadata={"source_authenticated": True})))
            before = path.read_bytes()
            for fmt in ("json", "text", "html"):
                data = subprocess.check_output([report.__file__, "report", root, "fixture", fmt],
                                               text=True, timeout=15)
                self.assertNotIn("hidden-message", data)
                self.assertNotIn("hidden-key", data)
                if fmt == "json":
                    value = json.loads(data)
                    self.assertFalse(value["source"]["source_authenticated"])
                    self.assertFalse(value["rights_inherited"])
                    self.assertFalse(value["task_completion_proven"])
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(Path(root).iterdir()), [path])
