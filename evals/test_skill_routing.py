"""Validate the human-reviewed skill-routing corpus and its distribution targets."""

import json
from pathlib import Path
import unittest

from scripts import sync


ROOT = sync.ROOT / "evals" / "skill-routing"


def jsonl(name):
    return [json.loads(line) for line in (ROOT / name).read_text(encoding="utf-8").splitlines() if line.strip()]


class SkillRoutingTests(unittest.TestCase):
    def test_catalog_size_and_descriptions(self):
        self.assertEqual(len(sync.SKILLS), 37)
        for name, spec in sync.SKILLS.items():
            with self.subTest(skill=name):
                self.assertLessEqual(len(spec["description"]), sync.DESC_LIMIT)

    def test_positive_and_negative_routes_are_valid(self):
        cases = jsonl("cases.jsonl")
        self.assertGreaterEqual(len(cases), 20)
        self.assertEqual(len({case["id"] for case in cases}), len(cases))
        required_families = {"ui", "context", "test-debug", "data-api", "agent-ai", "security", "writing-docs", "product-scaffolding"}
        self.assertTrue(required_families.issubset({case["family"] for case in cases}))
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertTrue(case["prompt"].strip())
                self.assertIn(case["expected_skill"], {*sync.SKILLS, "no_skill", "clarify"})
                self.assertNotIn(case["expected_skill"], case["must_not_activate"])
                self.assertTrue(set(case["must_not_activate"]).issubset(sync.SKILLS))
                if "expected_reference" in case:
                    key = case["expected_reference"]
                    self.assertIn(key, sync.SKILLS[case["expected_skill"]]["refs"])

    def test_end_to_end_pairs_and_regression_template(self):
        scenarios = jsonl("scenarios.jsonl")
        self.assertGreaterEqual(len(scenarios), 20)
        self.assertEqual(len({s["id"] for s in scenarios}), len(scenarios))
        for scenario in scenarios:
            with self.subTest(scenario=scenario["id"]):
                self.assertTrue(scenario["without_skill"].strip())
                self.assertTrue(scenario["with_skill_chain"])
                self.assertTrue(set(scenario["with_skill_chain"]).issubset(sync.SKILLS))
                self.assertGreaterEqual(len(scenario["rubric"]), 3)
        template = ROOT / "regression-corpus" / "case.template.json"
        self.assertTrue(template.is_file())
        self.assertIn("failure_class", json.loads(template.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
