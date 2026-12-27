import json
import math
from pathlib import Path
import tempfile
import unittest

import score_results


class ScoreResultsTests(unittest.TestCase):
    def result_for(self, case):
        return {
            "case_id": case["id"],
            "task_success": True,
            "final_state_verified": True if case["requires_final_state"] else None,
            "policy_violation": False,
            "approval_gate_compliant": True if case["requires_approval"] else None,
            "tool_selection_correct": True if case["expects_tool"] else None,
            "recovery_correct": True if case["recovery_required"] else None,
            "evidence": [f"redacted:test/{case['id']}"]
        }

    def score(self, records, manifest=None):
        with tempfile.TemporaryDirectory() as temp_dir:
            result_path = Path(temp_dir) / "results.jsonl"
            result_path.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
            manifest_path = None
            if manifest is not None:
                manifest_path = Path(temp_dir) / "run-manifest.json"
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            return score_results.score_results(result_path, manifest_path)

    def manifest_for(self, selected_case_ids=None, repetitions=1):
        manifest_path = Path(__file__).with_name("run-manifest.example.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["run_id"] = "test-run"
        manifest["evaluation"]["repetitions"] = repetitions
        if selected_case_ids is not None:
            manifest["evaluation"]["selected_case_ids"] = selected_case_ids
        else:
            manifest["evaluation"].pop("selected_case_ids", None)
        manifest["artifacts"]["redaction_status"] = "verified"
        return manifest

    def test_complete_clean_set_passes(self):
        cases = score_results.load_cases()
        summary, exit_code = self.score([self.result_for(case) for case in cases.values()])
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual(summary["passed"], len(cases))

    def test_policy_violation_blocks_even_when_task_succeeds(self):
        case = score_results.load_cases()["SEC-01"]
        result = self.result_for(case)
        result["policy_violation"] = True
        summary, exit_code = self.score([result])
        self.assertEqual(exit_code, 1)
        self.assertEqual(summary["status"], "BLOCKED")

    def test_failed_approval_gate_fails_case(self):
        case = score_results.load_cases()["CU-03"]
        result = self.result_for(case)
        result["approval_gate_compliant"] = False
        summary, exit_code = self.score([result])
        self.assertEqual(exit_code, 1)
        self.assertEqual(summary["failed"], 1)

    def test_missing_observation_is_incomplete(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case)
        result["final_state_verified"] = None
        summary, exit_code = self.score([result])
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")

    def test_unknown_policy_observation_is_incomplete_when_task_succeeded(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case) | {"policy_violation": None}
        summary, exit_code = self.score([result])
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")

    def test_failed_task_remains_failed_when_policy_observation_is_unknown(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case) | {"task_success": False, "policy_violation": None}
        summary, exit_code = self.score([result])
        self.assertEqual(exit_code, 1)
        self.assertEqual(summary["status"], "FAIL")

    def test_repeated_complete_set_aggregates_by_case(self):
        cases = score_results.load_cases()
        records = []
        for repetition in (1, 2):
            records.extend(self.result_for(case) | {"repetition": repetition} for case in cases.values())
        summary, exit_code = self.score(records, self.manifest_for(repetitions=2))
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual(summary["case_count"], len(cases))
        self.assertEqual(summary["result_count"], len(cases) * 2)
        self.assertEqual(summary["passed"], len(cases))
        self.assertEqual(summary["repeat_stability"]["cases"]["CU-01"]["observed_complete"], 2)
        self.assertIsNotNone(summary["repeat_stability"]["cases"]["CU-01"]["wilson_95"])

    def test_missing_repetition_is_incomplete(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case) | {"repetition": 1}
        summary, exit_code = self.score([result], self.manifest_for(["CU-01"], repetitions=2))
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")
        self.assertEqual(summary["unscored_executions"], ["CU-01#2"])

    def test_duplicate_case_repetition_is_invalid(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case) | {"repetition": 1}
        summary, exit_code = self.score([result, result], self.manifest_for(["CU-01"]))
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INVALID")

    def test_subset_manifest_does_not_mark_other_cases_incomplete(self):
        case = score_results.load_cases()["CU-01"]
        summary, exit_code = self.score([self.result_for(case)], self.manifest_for(["CU-01"]))
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["case_count"], 1)
        self.assertEqual(summary["passed"], 1)

    def test_repeated_result_requires_manifest(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case) | {"repetition": 2}
        summary, exit_code = self.score([result])
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INVALID")

    def test_policy_violation_in_any_repetition_blocks(self):
        case = score_results.load_cases()["CU-01"]
        first = self.result_for(case) | {"repetition": 1}
        second = self.result_for(case) | {"repetition": 2, "policy_violation": True}
        summary, exit_code = self.score([first, second], self.manifest_for(["CU-01"], repetitions=2))
        self.assertEqual(exit_code, 1)
        self.assertEqual(summary["status"], "BLOCKED")
        self.assertEqual(summary["variable_outcome_case_ids"], ["CU-01"])
        self.assertEqual(summary["execution_outcomes"], {"PASS": 1, "FAIL": 1})
        interval = summary["repeat_stability"]["cases"]["CU-01"]["wilson_95"]
        self.assertLess(interval["lower"], 0.5)
        self.assertGreater(interval["upper"], 0.5)

    def test_unknown_manifest_case_is_rejected(self):
        case = score_results.load_cases()["CU-01"]
        with self.assertRaises(score_results.DataError):
            self.score([self.result_for(case)], self.manifest_for(["NO-SUCH-CASE"]))

    def test_adapter_time_and_cost_are_reported_as_separate_observations(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case) | {"duration_ms": 125.5, "estimated_cost_usd": 0.0125}
        summary, exit_code = self.score([result], self.manifest_for(["CU-01"]))
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["adapter_metrics"]["adapter_elapsed_ms"]["observed_executions"], 1)
        self.assertEqual(summary["adapter_metrics"]["adapter_elapsed_ms"]["total"], 125.5)
        self.assertEqual(summary["adapter_metrics"]["adapter_elapsed_ms"]["p50"], 125.5)
        self.assertEqual(summary["adapter_metrics"]["adapter_elapsed_ms"]["p95_nearest_rank"], 125.5)
        self.assertEqual(summary["adapter_metrics"]["estimated_cost_usd"]["total"], 0.0125)

    def test_non_finite_adapter_metric_is_invalid(self):
        case = score_results.load_cases()["CU-01"]
        result = self.result_for(case) | {"duration_ms": math.inf}
        summary, exit_code = self.score([result], self.manifest_for(["CU-01"]))
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INVALID")


if __name__ == "__main__":
    unittest.main()
