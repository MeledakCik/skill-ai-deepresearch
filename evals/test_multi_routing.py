import json
from pathlib import Path
import unittest

from scripts.sync import SKILLS

HERE = Path(__file__).resolve().parent / "skill-routing" / "multi"


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line]


class MultiRoutingTests(unittest.TestCase):
    def test_labels_are_separate_and_valid(self):
        prompts = read(HERE / "prompts.jsonl")
        labels = read(HERE / "labels.jsonl")
        self.assertEqual(len(prompts), 24)
        self.assertEqual(len({r["id"] for r in prompts}), 24)
        self.assertEqual({r["id"] for r in prompts}, {r["id"] for r in labels})
        self.assertTrue(all(set(r) == {"id", "prompt"} for r in prompts))
        self.assertTrue(all(set(r["skills"]) <= set(SKILLS) for r in labels))
        self.assertTrue(all(len(r["skills"]) == len(set(r["skills"])) for r in labels))

    def test_recorded_run_counts(self):
        run = HERE / "runs/v18.2.0-01"
        rows = read(run / "results.jsonl")
        summary = json.loads((run / "summary.json").read_text(encoding="utf8"))
        self.assertEqual(len(rows), summary["unique_cases"] * summary["repetitions"])
        self.assertEqual(sum(r["exact"] is True for r in rows), summary["exact"])
        self.assertEqual(len({(r["id"], r["repetition"]) for r in rows}), len(rows))


if __name__ == "__main__":
    unittest.main()
