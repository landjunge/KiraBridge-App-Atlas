import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("eos_probe", ROOT / "scripts" / "eos_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class EosProbeTest(unittest.TestCase):
    def test_osc_round_trip(self):
        packet = probe.encode("/eos/newcmd", "Chan 1 At 5 Enter", 3, 0.5)
        self.assertEqual(len(packet) % 4, 0)
        self.assertEqual(probe.decode(packet), ("/eos/newcmd", ["Chan 1 At 5 Enter", 3, 0.5]))

    def test_slip_escapes_frame_bytes(self):
        framed = probe.frame(bytes([0xC0, 0xDB]))
        self.assertEqual(framed, bytes([0xC0, 0xDB, 0xDC, 0xDB, 0xDD, 0xC0]))


class EosContractTest(unittest.TestCase):
    def test_routes(self):
        contract = json.loads((ROOT / "docs/contracts/eos-routes-v1.json").read_text("utf-8"))
        self.assertEqual(contract["format"], "kb-eosroutes/1")
        routes = {route["id"]: route for route in contract["routes"]}
        self.assertEqual(len(routes), len(contract["routes"]))
        states = {"verified", "broken", "no_effect", "unreliable", "failed"}
        self.assertTrue(all(route["status"] in states for route in routes.values()))
        self.assertEqual(routes["fire_cue"]["status"], "broken")
        self.assertEqual(routes["go_to_cue"]["status"], "verified")
