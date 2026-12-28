import json
from pathlib import Path
import unittest
from scripts import sync

ROOT = Path(__file__).resolve().parent / "skill-routing" / "paired"

class PairedDecisionContracts(unittest.TestCase):
    def test_decisions_and_recorded_results(self):
        cases = [json.loads(line) for line in (ROOT / "decisions.jsonl").read_text(encoding="utf8").splitlines()]
        self.assertEqual(len({case["id"] for case in cases}), len(cases))
        self.assertGreaterEqual(len(cases), 20)
        for case in cases:
            self.assertIn(case["skill"], sync.SKILLS)
            self.assertEqual(len(set(case["choices"])), len(case["choices"]))
            self.assertIn(case["expected"], case["choices"])
        run = ROOT / "runs" / "dec-20261228-01"
        results = [json.loads(line) for line in (run / "results.jsonl").read_text(encoding="utf8").splitlines()]
        self.assertEqual(len(results), len(cases) * 2)
        by_id = {case["id"]: case for case in cases}
        self.assertEqual(len({(r["id"], r["mode"]) for r in results}), len(results))
        for row in results:
            if row["correct"] is not None:
                self.assertEqual(row["correct"], row["choice"] == by_id[row["id"]]["expected"])

if __name__ == "__main__":
    unittest.main()
