import json
import unittest
from pathlib import Path

CONTRACT = Path(__file__).parents[1] / "docs/contracts/logic-retro-synth-v1.json"


class RetroSynthContract(unittest.TestCase):
    def test_contract_is_consistent(self):
        data = json.loads(CONTRACT.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], "kb-logicsynth/1")
        parameters = data["parameters"]
        self.assertEqual(len({p["id"] for p in parameters}), len(parameters))
        slots = [(p["mcu"]["page"], p["mcu"]["vpot"]) for p in parameters if p["mcu"]]
        self.assertEqual(len(set(slots)), len(slots))
        for parameter in parameters:
            self.assertTrue(set(parameter["modes"]) <= {"Sync", "Analog", "Table", "FM"})
            if parameter["write"].startswith("verified_all"):
                self.assertIn("range", parameter)


if __name__ == "__main__":
    unittest.main()
