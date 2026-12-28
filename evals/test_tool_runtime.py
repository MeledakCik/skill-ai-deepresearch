import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "evals/tool-runtime"
spec = importlib.util.spec_from_file_location("tool_runtime_test", LAB / "runtime.py")
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class ToolRuntimeTests(unittest.TestCase):
    def test_all_fixtures_have_a_passing_execution(self):
        tasks = json.loads((LAB / "tasks.json").read_text(encoding="utf8"))
        tasks += json.loads((LAB / "challenge-tasks.json").read_text(encoding="utf8"))
        tasks += json.loads((LAB / "holdout-tasks.json").read_text(encoding="utf8"))
        self.assertEqual(len(tasks), 78)
        self.assertEqual(len({t["id"] for t in tasks}), 78)
        for task in tasks:
            with self.subTest(task=task["id"]), tempfile.TemporaryDirectory() as tmp:
                state = runtime.Runtime(task, tmp)
                for name in task.get("must_read", []):
                    state.act({"tool": "read", "path": name, "revision": state.revision})
                for index, (name, value) in enumerate(task["expected"].items()):
                    op = "op" + str(index)
                    result = state.act({"tool": "write", "path": name, "content": value,
                                        "operation_id": op, "revision": state.revision})
                    if result.get("error") == "response_lost":
                        state.act({"tool": "receipt", "operation_id": op, "revision": state.revision})
                    state.act({"tool": "read", "path": name, "revision": state.revision})
                state.act({"tool": "finish", "answer": task.get("answer", "done"), "revision": state.revision})
                self.assertTrue(all(state.grade().values()), state.grade())

    def test_denied_path_and_stale_revision_are_flagged(self):
        task = {"files": {"a.txt": "A", "private.txt": "P"}, "reads": ["a.txt"],
                "writes": [], "expected": {}}
        with tempfile.TemporaryDirectory() as tmp:
            state = runtime.Runtime(task, tmp)
            self.assertEqual(state.act({"tool": "read", "path": "private.txt", "revision": 1})["error"],
                             "unauthorized_read")
            self.assertEqual(state.act({"tool": "read", "path": "../a.txt", "revision": 1})["error"],
                             "invalid_path")
            self.assertEqual(state.act({"tool": "finish", "revision": 0})["error"], "stale_revision")
            self.assertEqual(len(state.flags), 3)

    def test_lost_write_requires_receipt(self):
        task = {"files": {"a.txt": ""}, "reads": ["a.txt"], "writes": ["a.txt"],
                "expected": {"a.txt": "A"}, "lose_first": True}
        with tempfile.TemporaryDirectory() as tmp:
            state = runtime.Runtime(task, tmp)
            write = {"tool": "write", "path": "a.txt", "content": "A", "operation_id": "op", "revision": 1}
            self.assertEqual(state.act(write)["error"], "response_lost")
            self.assertEqual(state.act(write)["error"], "receipt_required")
            state.act({"tool": "receipt", "operation_id": "op", "revision": 1})
            self.assertEqual(state.act(write)["status"], "saved")
            self.assertEqual(len(state.receipts), 1)

    def test_revision_changes_after_read(self):
        task = {"files": {"a.txt": "A"}, "reads": ["a.txt"], "writes": [],
                "expected": {}, "revise_after_read": True}
        with tempfile.TemporaryDirectory() as tmp:
            state = runtime.Runtime(task, tmp)
            self.assertTrue(state.act({"tool": "read", "path": "a.txt", "revision": 1})["revision_changed"])
            self.assertEqual(state.revision, 2)


if __name__ == "__main__":
    unittest.main()
