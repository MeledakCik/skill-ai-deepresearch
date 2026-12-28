"""Coverage and distribution checks for every published catalog skill."""
import json
import re
import importlib.util
import unittest

from scripts import sync
spec = importlib.util.spec_from_file_location("catalog_audit_runner", sync.ROOT / "evals/catalog-audit/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
load_cases = runner.load_cases

ROOT = sync.ROOT


class CatalogAuditTests(unittest.TestCase):
    def test_each_skill_has_one_decision(self):
        rows = load_cases()
        self.assertEqual({r["skill"] for r in rows}, set(sync.SKILLS))
        self.assertEqual(len(rows), len(sync.SKILLS))
        for row in rows:
            with self.subTest(case=row["id"]):
                self.assertTrue(row["scenario"].strip())
                self.assertGreaterEqual(len(row["choices"]), 3)
                self.assertEqual(row["choices"].count(row["expected"]), 1)

    def test_all_native_copies_match_and_references_resolve(self):
        _, version = sync.frontmatter(sync.SRC.read_text(encoding="utf8"))
        for name in sync.SKILLS:
            base = ROOT / "skills" / name
            core = (base / "SKILL.md").read_bytes()
            text = core.decode("utf8")
            self.assertIn('version: "' + version + '"', text)
            for ref in re.findall(r'\x60(references/[^\x60\n]+\.md)\x60', text):
                with self.subTest(skill=name, reference=ref):
                    self.assertTrue((base / ref).is_file())
            for native in sync.NATIVE_DIRS:
                copy = ROOT / native / name
                with self.subTest(skill=name, native=native):
                    self.assertEqual((copy / "SKILL.md").read_bytes(), core)
                    expected = {p.name: p.read_bytes() for p in (base / "references").glob("*.md")}
                    actual = {p.name: p.read_bytes() for p in (copy / "references").glob("*.md")}
                    self.assertEqual(actual, expected)

    def test_artifact_rubrics_and_recorded_checks(self):
        lab = ROOT / "evals/catalog-audit"
        for rubric_name, run_name in (("artifact-rubrics.json", "artifacts-v18.3.0-01"),
                                       ("artifact-rubrics-v2.json", "artifacts-v18.3.0-02")):
            rules = json.loads((lab / rubric_name).read_text(encoding="utf8"))
            self.assertEqual(set(rules), set(sync.SKILLS))
            for patterns in rules.values():
                self.assertEqual(len(patterns), 2)
                for pattern in patterns:
                    re.compile(pattern, re.I)
            rows = [json.loads(line) for line in (lab / "runs" / run_name / "results.jsonl").read_text(encoding="utf8").splitlines()]
            self.assertEqual(len(rows), 2 * len(sync.SKILLS))
            for row in rows:
                if row["answer"] is not None:
                    checks = [bool(re.search(pattern, row["answer"][field], re.I))
                              for pattern, field in zip(rules[row["skill"]], ("action", "verification"))]
                    self.assertEqual(row["checks"], checks)
                    self.assertEqual(row["passed"], all(checks))

    def test_recorded_routing_summary(self):
        run = ROOT / "evals/catalog-audit/runs/routing-v18.3.0-01"
        rows = [json.loads(line) for line in (run / "results.jsonl").read_text(encoding="utf8").splitlines()]
        summary = json.loads((run / "summary.json").read_text(encoding="utf8"))
        self.assertEqual(len(rows), len({r["id"] for r in rows}))
        self.assertEqual(summary["cases"], len(rows))
        for row in rows:
            self.assertEqual(row["correct"], row["actual"] == row["expected"] if row["actual"] is not None else None)
        self.assertEqual(summary["correct"], sum(r["correct"] is True for r in rows))
        self.assertEqual(summary["incomplete"], sum(r["correct"] is None for r in rows))

    def test_recorded_decisions_match_results(self):
        run = ROOT / "evals/catalog-audit/runs/v18.3.0-01"
        cases = {r["id"]: r for r in load_cases()}
        rows = [json.loads(l) for l in (run / "results.jsonl").read_text(encoding="utf8").splitlines()]
        self.assertEqual(len(rows), 2 * len(cases))
        self.assertEqual({(r["id"], r["mode"]) for r in rows},
                         {(id, mode) for id in cases for mode in ("base", "skill")})
        for row in rows:
            if row["correct"] is not None:
                self.assertEqual(row["correct"], row["choice"] == cases[row["id"]]["expected"])


if __name__ == "__main__":
    unittest.main()
