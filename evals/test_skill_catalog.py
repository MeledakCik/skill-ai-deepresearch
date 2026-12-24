"""Check the skill catalog: ceiling, trigger limits, trigger tests, dates and unsafe content."""

from collections import Counter
from datetime import date
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import sync  # noqa: E402

MAX_SKILLS = 28
MAX_AGE_DAYS = 365
CONFLICTS = [
    {"web-ui-design", "ui-component-motion"},
    {"token-efficiency", "usage-limit-recovery", "codebase-memory"},
    {"software-testing", "debugging-and-observability"},
    {"database-and-storage", "api-backend-architecture", "infrastructure-iac", "performance-and-cost-engineering"},
    {"ai-llm-engineering", "mcp-workspace", "hermes-agent"},
    {"application-security", "incident-response-and-forensics"},
    {"academic-writing", "natural-writing", "technical-docs-and-adr"},
]
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}|"
                    r"\bsk-[A-Za-z0-9_-]{24,}|\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.")


def rows(heading):
    text = (ROOT / "evals/trigger-tests.md").read_text(encoding="utf-8")
    part = text.split(heading, 1)[1].split("\n## ", 1)[0]
    table = [[c.strip() for c in line.strip("|").split("|")] for line in part.splitlines() if line.startswith("| ")]
    return table[1:]


def references():
    return sorted((ROOT / "skills").glob("*/references/*.md"))


class Catalog(unittest.TestCase):
    def test_ceiling_and_descriptions(self):
        self.assertLessEqual(len(sync.SKILLS), MAX_SKILLS, "Put the topic in an existing skill's references")
        for name, spec in sync.SKILLS.items():
            with self.subTest(name):
                self.assertLessEqual(len(spec["description"]), 700)
                self.assertRegex(spec["description"], r"\bUse\b")

    def test_neighbors_state_a_limit(self):
        for name in set().union(*CONFLICTS):
            with self.subTest(name):
                self.assertRegex(sync.SKILLS[name]["description"], r"\bNot (for|to)\b")

    def test_every_skill_has_trigger_prompts(self):
        positive, near = rows("# Trigger tests"), rows("## Near-miss pairs")
        prompts = [r[0] for r in positive + near + rows("## Should NOT trigger any skill")]
        self.assertEqual([p for p, n in Counter(prompts).items() if n > 1], [], "Duplicate prompt")
        self.assertLessEqual({r[1] for r in positive + near} | {r[2] for r in near}, set(sync.SKILLS))
        self.assertTrue(all(r[1] != r[2] for r in near))
        count = Counter(r[1] for r in positive + near)
        self.assertEqual([n for n in sync.SKILLS if count[n] < 2], [])

    def test_conflict_groups_have_near_misses(self):
        near = rows("## Near-miss pairs")
        for group in CONFLICTS:
            covered = {r[1] for r in near if r[1] in group}
            with self.subTest(sorted(group)):
                self.assertEqual(group - covered, set())

    def test_reference_links_resolve_and_dates_are_current(self):
        for path in references():
            text = path.read_text(encoding="utf-8")
            for found in re.findall(r"(?m)^last_verified: (.*)$", text):
                with self.subTest(path.name):
                    age = (date.today() - date.fromisoformat(found)).days
                    self.assertGreaterEqual(age, -1)
                    if age > MAX_AGE_DAYS:
                        print(f"Recheck {path.relative_to(ROOT)}: last verified {found}")
        for name in sync.SKILLS:
            folder = ROOT / "skills" / name
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            for link in re.findall(r"references/[a-z0-9-]+\.md", text):
                self.assertTrue((folder / link).is_file(), f"{name}: {link}")

    def test_skill_names_in_text_exist(self):
        # A handoff to a skill that was renamed or folded away would send the agent nowhere.
        pattern = re.compile(r"`([a-z]+(?:-[a-z]+)+)`")
        folded = {"networking-and-edge", "data-pipeline-and-etl", "privacy-and-compliance",
                  "product-discovery-and-specs", "document-pdf-engineering"}
        for path in [*references(), *(ROOT / "skills").glob("*/SKILL.md")]:
            self.assertEqual(folded & set(pattern.findall(path.read_text(encoding="utf-8"))), set(), path.name)

    def test_no_secret_values(self):
        for path in [*references(), *(ROOT / "skills").glob("*/SKILL.md"), *(ROOT / "evals").glob("*.md")]:
            self.assertIsNone(SECRET.search(path.read_text(encoding="utf-8")), path)


class Corpus(unittest.TestCase):
    def load(self, relative):
        return [json.loads(line) for line in (ROOT / relative).read_text(encoding="utf-8").splitlines() if line.strip()]

    def test_end_to_end_scenarios(self):
        cases = self.load("evals/end-to-end/scenarios.jsonl")
        self.assertGreaterEqual(len(cases), 3)
        self.assertEqual(len({c["id"] for c in cases}), len(cases))
        for case in cases:
            with self.subTest(case["id"]):
                self.assertLessEqual(set(case["skills"]), set(sync.SKILLS))
                self.assertTrue(case["prompt"] and case["fixture"])
                self.assertTrue(any(c["critical"] for c in case["checks"]))
                self.assertGreaterEqual(len(case["checks"]), 4)

    def test_regression_cases(self):
        for case in self.load("evals/regressions/cases.jsonl"):
            with self.subTest(case.get("id")):
                self.assertEqual(set(case), {"id", "date", "version", "kind", "skill", "prompt", "observed",
                                             "expected", "check", "fixed_in"})
                date.fromisoformat(case["date"])
                self.assertIn(case["kind"], {"wrong-trigger", "missed-trigger", "wrong-output", "unsafe-action", "distribution"})
                self.assertIn(case["skill"], sync.SKILLS)


if __name__ == "__main__":
    unittest.main()
