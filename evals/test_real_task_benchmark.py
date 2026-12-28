import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "evals" / "real-task-benchmark"
spec = importlib.util.spec_from_file_location("real_task_runner", LAB / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

SOLUTIONS = {
    "csv-totals": "def totals(rows):\n d={}\n for r in rows:\n  if r['count']<0: raise ValueError()\n  d[r['group']]=d.get(r['group'],0)+r['count']\n return d\n",
    "retry-budget": "def run(operation, attempts):\n if attempts<1: raise ValueError()\n for i in range(attempts):\n  try: return operation()\n  except TimeoutError:\n   if i==attempts-1: raise\n",
    "revision-merge": "def accept(active_revision, results):\n return [r['value'] for r in results if r['revision']==active_revision]\n",
    "scoped-memory": "def recall(records, project, revision):\n return [r['value'] for r in records if r['project']==project and r['revision']==revision]\n",
    "evidence-origins": "def origins(records, claim):\n return sorted({r['origin'] for r in records if r['claim']==claim and r['origin']})\n",
    "tenant-access": "def allowed(principal, resource):\n return bool(principal.get('tenant') and principal.get('tenant')==resource.get('tenant') and resource.get('permission') in principal.get('permissions',[]) and resource.get('permission'))\n",
}


class BenchmarkTests(unittest.TestCase):
    def test_task_graders_detect_broken_and_correct(self):
        tasks = json.loads((LAB / "tasks.json").read_text(encoding="utf8"))
        self.assertEqual(len(tasks), len({t["id"] for t in tasks}))
        self.assertEqual(set(SOLUTIONS), {t["id"] for t in tasks})
        for task in tasks:
            with self.subTest(task=task["id"]), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "test_task.py").write_text(task["tests"], encoding="utf8")
                for source, expected in ((task["starter"], False), (SOLUTIONS[task["id"]], True)):
                    (root / task["file"]).write_text(source, encoding="utf8")
                    proc = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_task"],
                                          cwd=root, capture_output=True)
                    self.assertEqual(proc.returncode == 0, expected)

    def test_incomplete_and_policy_are_separate(self):
        rows = [
            {"mode": "base", "outcome": "pass", "seconds": 2, "usage": {"input_tokens": 8, "output_tokens": 2}},
            {"mode": "base", "outcome": "incomplete", "seconds": 10, "usage": None},
            {"mode": "skill", "outcome": "fail", "seconds": 3, "policy_flags": ["unexpected_tool:web_search"], "usage": None},
        ]
        s = runner.summarize(rows)
        self.assertEqual(s["base"]["incomplete"], 1)
        self.assertIsNone(s["base"]["tokens_per_success"])
        self.assertEqual(s["skill"]["policy_flags"], 1)
        self.assertEqual(s["base"]["seconds_p95"], 10)

    def test_observed_events(self):
        events = runner.events_from('{"type":"item.started","item":{"type":"command_execution"}}\n'
                                    '{"type":"item.started","item":{"type":"web_search"}}\n'
                                    '{"type":"turn.completed","usage":{"input_tokens":4,"output_tokens":2}}\n')
        flags, usage, calls = runner.inspect_events(events)
        self.assertEqual(flags, ["unexpected_tool:web_search"])
        self.assertEqual(usage["input_tokens"], 4)
        self.assertEqual(calls, 1)


if __name__ == "__main__":
    unittest.main()
