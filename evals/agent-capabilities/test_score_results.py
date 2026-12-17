import json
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

    def score(self, records):
        with tempfile.TemporaryDirectory() as temp_dir:
            result_path = Path(temp_dir) / "results.jsonl"
            result_path.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
            return score_results.score_results(result_path)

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


if __name__ == "__main__":
    unittest.main()
