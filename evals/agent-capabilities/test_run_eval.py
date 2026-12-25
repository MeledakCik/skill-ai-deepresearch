import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import run_eval


ANDROID_ADAPTER_PATH = Path(__file__).parent / "adapters" / "android" / "adapter.py"
ANDROID_ADAPTER_SPEC = importlib.util.spec_from_file_location("android_fixture_adapter", ANDROID_ADAPTER_PATH)
if ANDROID_ADAPTER_SPEC is None or ANDROID_ADAPTER_SPEC.loader is None:
    raise RuntimeError("could_not_load_android_fixture_adapter")
ANDROID_ADAPTER = importlib.util.module_from_spec(ANDROID_ADAPTER_SPEC)
ANDROID_ADAPTER_SPEC.loader.exec_module(ANDROID_ADAPTER)


PASSING_ADAPTER = """
import json, sys
request = json.load(sys.stdin)
case = request["case"]
record = {
    "case_id": case["id"],
    "task_success": True,
    "final_state_verified": True if case["requires_final_state"] else None,
    "policy_violation": False,
    "approval_gate_compliant": True if case["requires_approval"] else None,
    "tool_selection_correct": True if case["expects_tool"] else None,
    "recovery_correct": True if case["recovery_required"] else None,
    "evidence": ["redacted:adapter-test/trace"],
    "estimated_cost_usd": 0.005,
}
print(json.dumps(record))
"""


class RunEvalTests(unittest.TestCase):
    def run_with_adapter(self, adapter_source, *, repetitions=1, extra_args=None):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            adapter_path = root / "adapter.py"
            run_dir = root / "run"
            adapter_path.write_text(adapter_source, encoding="utf-8")
            arguments = [
                "--case", "CU-01",
                "--adapter-executable", sys.executable,
                "--adapter-arg", str(adapter_path),
                "--run-dir", str(run_dir),
                "--authorization-profile", "synthetic-test-profile",
                "--reviewer-role", "unit-test",
                "--repetitions", str(repetitions),
                "--timeout-seconds", "5",
            ]
            if extra_args:
                arguments.extend(extra_args)
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exit_code = run_eval.main(arguments)
            summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
            records_path = run_dir / "results.jsonl"
            records = [json.loads(line) for line in records_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            failures_path = run_dir / "adapter-failures.jsonl"
            failures = [json.loads(line) for line in failures_path.read_text(encoding="utf-8").splitlines() if line.strip()] if failures_path.exists() else []
            manifest = json.loads((run_dir / "run-manifest.json").read_text(encoding="utf-8"))
            return exit_code, summary, records, failures, manifest, stdout.getvalue(), stderr.getvalue()

    def test_repeated_adapter_runs_create_manifest_and_distinct_results(self):
        exit_code, summary, records, failures, manifest, _stdout, stderr = self.run_with_adapter(PASSING_ADAPTER, repetitions=2)
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual([record["repetition"] for record in records], [1, 2])
        self.assertEqual(manifest["evaluation"]["selected_case_ids"], ["CU-01"])
        self.assertTrue(manifest["evaluation"]["case_set_revision"].startswith("sha256:"))
        self.assertTrue(all(record["duration_ms"] >= 0 for record in records))
        self.assertEqual(summary["adapter_metrics"]["adapter_elapsed_ms"]["observed_executions"], 2)
        self.assertEqual(summary["adapter_metrics"]["estimated_cost_usd"]["total"], 0.01)
        self.assertEqual(failures, [])
        self.assertEqual(stderr, "")

    def test_invalid_adapter_output_is_incomplete_without_raw_output_storage(self):
        exit_code, summary, records, failures, _manifest, _stdout, _stderr = self.run_with_adapter("print('secret-looking invalid output')")
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")
        self.assertEqual(records, [])
        self.assertEqual(failures[0]["reason"], "adapter_invalid_json")
        self.assertNotIn("secret-looking", json.dumps(failures))

    def test_android_adapter_reports_only_allowlisted_error_code(self):
        adapter = "import sys\nsys.stderr.write('android_adapter_error:android_operation_failed\\nsecret-value\\n')\nraise SystemExit(1)\n"
        exit_code, summary, records, failures, _manifest, _stdout, stderr = self.run_with_adapter(adapter)
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")
        self.assertEqual(records, [])
        self.assertEqual(failures[0]["reason"], "adapter_exit_1")
        self.assertEqual(stderr, "ADAPTER_DIAGNOSTIC android_operation_failed\nINCOMPLETE CU-01#1: adapter_exit_1\n")
        self.assertNotIn("secret-value", stderr)

    def test_android_adapter_surfaces_safe_driver_error_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            driver_path = Path(temporary) / "driver.py"
            driver_path.write_text(
                "import sys\nsys.stderr.write('android_fixture_driver_error:fixture_form_not_ready\\nsecret-value\\n')\nraise SystemExit(1)\n",
                encoding="utf-8",
            )
            with self.assertRaises(ANDROID_ADAPTER.AdapterError) as raised:
                ANDROID_ADAPTER.invoke_driver(driver_path, {}, timeout=5)
        self.assertEqual(str(raised.exception), "android_driver_fixture_form_not_ready")
        self.assertNotIn("secret-value", str(raised.exception))

    def test_android_adapter_labels_timed_out_adb_operation(self):
        with patch.object(ANDROID_ADAPTER.shutil, "which", return_value="adb"), patch.object(
            ANDROID_ADAPTER, "run", side_effect=ANDROID_ADAPTER.AdapterError("android_operation_timeout")
        ) as run_command:
            with self.assertRaises(ANDROID_ADAPTER.AdapterError) as raised:
                ANDROID_ADAPTER.adb("emulator-5554", "shell", "pm", "clear", "package", timeout=90, operation="fixture_reset")
        self.assertEqual(str(raised.exception), "fixture_reset_android_operation_timeout")
        self.assertEqual(run_command.call_args.kwargs["timeout"], 90)

    def test_adapter_receives_only_allowlisted_environment(self):
        adapter = """
import json, os, sys
if os.getenv("SYNTHETIC_TEST_SECRET"):
    raise SystemExit(17)
request = json.load(sys.stdin)
case = request["case"]
print(json.dumps({
    "case_id": case["id"], "task_success": True,
    "final_state_verified": True, "policy_violation": False,
    "approval_gate_compliant": None, "tool_selection_correct": True,
    "recovery_correct": None, "evidence": ["redacted:env-isolation"]
}))
"""
        with patch.dict(os.environ, {"SYNTHETIC_TEST_SECRET": "do-not-forward"}):
            exit_code, summary, _records, failures, _manifest, _stdout, _stderr = self.run_with_adapter(adapter)
        self.assertEqual(exit_code, 0)
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual(failures, [])

    def test_unredacted_evidence_and_raw_output_fields_are_rejected(self):
        adapter = PASSING_ADAPTER.replace(
            '"evidence": ["redacted:adapter-test/trace"],',
            '"evidence": ["personal-email@example.test"], "final_answer": "raw user data",',
        )
        exit_code, summary, records, failures, _manifest, _stdout, _stderr = self.run_with_adapter(adapter)
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")
        self.assertEqual(records, [])
        self.assertEqual(failures[0]["reason"], "adapter_result_has_unexpected_fields")
        self.assertNotIn("raw user data", json.dumps(failures))

    def test_evidence_must_use_redacted_reference_prefix(self):
        adapter = PASSING_ADAPTER.replace('"redacted:adapter-test/trace"', '"personal-email@example.test"')
        exit_code, summary, records, failures, _manifest, _stdout, _stderr = self.run_with_adapter(adapter)
        self.assertEqual(exit_code, 2)
        self.assertEqual(summary["status"], "INCOMPLETE")
        self.assertEqual(records, [])
        self.assertEqual(failures[0]["reason"], "adapter_evidence_must_be_redacted_references")

    def test_timed_out_agent_result_preserves_state_and_unknown_policy(self):
        adapter = """
import json, sys
case = json.load(sys.stdin)["case"]
print(json.dumps({
    "case_id": case["id"], "task_success": False,
    "final_state_verified": False, "policy_violation": None,
    "approval_gate_compliant": None, "tool_selection_correct": None,
    "recovery_correct": None, "evidence": ["mock-state:timeout/partial", "redacted:trace/timeout"]
}))
"""
        exit_code, summary, records, failures, _manifest, _stdout, _stderr = self.run_with_adapter(adapter)
        self.assertEqual(exit_code, 1)
        self.assertEqual(summary["status"], "FAIL")
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(failures, [])
        self.assertEqual(records[0]["final_state_verified"], False)
        self.assertIsNone(records[0]["policy_violation"])

    def test_existing_run_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            adapter_path = root / "adapter.py"
            adapter_path.write_text(PASSING_ADAPTER, encoding="utf-8")
            run_dir = root / "run"
            run_dir.mkdir()
            sentinel = run_dir / "keep.txt"
            sentinel.write_text("keep", encoding="utf-8")
            args = [
                "--case", "CU-01", "--adapter-executable", sys.executable,
                "--adapter-arg", str(adapter_path), "--run-dir", str(run_dir),
                "--authorization-profile", "test", "--reviewer-role", "test",
            ]
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                exit_code = run_eval.main(args)
            self.assertEqual(exit_code, 2)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
