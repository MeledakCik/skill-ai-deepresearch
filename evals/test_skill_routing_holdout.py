"""Contracts for the isolated skill-routing holdout runner."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

from scripts import sync


ROOT = sync.ROOT / "evals" / "skill-routing"
sys.path.insert(0, str(ROOT))
import run_holdout  # noqa: E402


class SkillRoutingHoldoutTests(unittest.TestCase):
    def setUp(self):
        self.prompts, self.labels, self.skills = run_holdout.load_holdout()

    def test_holdout_is_separate_and_covers_every_catalog_skill(self):
        self.assertEqual(len(self.prompts), 117)
        self.assertEqual(len({row["prompt"] for row in self.prompts}), 117)
        self.assertEqual(set(self.labels.values()), set(sync.SKILLS) | {"no_skill", "clarify"})
        self.assertTrue(all(set(case) == {"id", "prompt"} for case in self.prompts))
        self.assertTrue(all("expected_skill" not in case for case in self.prompts))

    def adapter_source(self, *, corrupt=False):
        expected = json.dumps(self.labels, ensure_ascii=False)
        return f"""
import json, sys
request = json.load(sys.stdin)
assert set(request) == {{'protocol_version', 'run_id', 'repetition', 'timeout_seconds', 'skill_names', 'cases'}}
assert all(set(case) == {{'id', 'prompt'}} for case in request['cases'])
expected = json.loads({json.dumps(expected)})
predictions = [{{'id': case['id'], 'selected_skill': expected[case['id']]}} for case in request['cases']]
if {corrupt!r}:
    predictions[0]['selected_skill'] = 'not-a-real-skill'
print(json.dumps({{'predictions': predictions, 'usage': {{'input_tokens': 120, 'output_tokens': 31}}}}))
"""

    def run_adapter(self, *, repetitions=1, corrupt=False, existing=False):
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        adapter = root / "adapter.py"
        adapter.write_text(self.adapter_source(corrupt=corrupt), encoding="utf-8")
        run_dir = root / "run"
        if existing:
            run_dir.mkdir()
            (run_dir / "sentinel").write_text("keep", encoding="utf-8")
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = run_holdout.main([
                "--adapter-executable", sys.executable,
                "--adapter-arg", str(adapter),
                "--run-dir", str(run_dir),
                "--repetitions", str(repetitions),
                "--timeout-seconds", "5",
            ])
        return temporary, root, run_dir, exit_code, stdout.getvalue(), stderr.getvalue()

    def test_holdout_labels_are_scored_after_adapter_and_repeats_are_preserved(self):
        temporary, _root, run_dir, exit_code, _stdout, stderr = self.run_adapter(repetitions=2)
        self.addCleanup(temporary.cleanup)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        records = [json.loads(line) for line in (run_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(exit_code, 0)
        self.assertEqual(stderr, "")
        self.assertEqual(summary["status"], "COMPLETE")
        self.assertEqual(summary["expected_executions"], 234)
        self.assertEqual(summary["correct"], 234)
        self.assertEqual(len(records), 234)
        self.assertEqual({record["repetition"] for record in records}, {1, 2})
        self.assertEqual(summary["case_route_unanimity"]["unanimous_cases"], 117)
        self.assertEqual(summary["per_expected_skill"]["software-testing"]["unique_cases"], 3)
        self.assertEqual(summary["per_expected_skill"]["software-testing"]["executions"], 6)

    def test_invalid_skill_is_incomplete_and_raw_adapter_output_is_not_saved(self):
        temporary, _root, run_dir, exit_code, _stdout, _stderr = self.run_adapter(corrupt=True)
        self.addCleanup(temporary.cleanup)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        failures = [json.loads(line) for line in (run_dir / "failures.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")
        self.assertEqual(failures[0]["reason"], "prediction_skill_invalid")
        self.assertFalse((run_dir / "results.jsonl").read_text(encoding="utf-8").strip())
        self.assertNotIn("not-a-real-skill", json.dumps(failures))

    def test_existing_run_directory_is_not_overwritten(self):
        temporary, _root, run_dir, exit_code, _stdout, _stderr = self.run_adapter(existing=True)
        self.addCleanup(temporary.cleanup)
        self.assertEqual(exit_code, 2)
        self.assertEqual((run_dir / "sentinel").read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
