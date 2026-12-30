from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from evals.focus19 import assess
from scripts import managed, number_check, reading_plan, sync, task_plan, verify_result, workflow


class Tools(unittest.TestCase):
    def setUp(self):
        self.task = assess.load(assess.HERE / "example.json")

    def test_routing_matrix(self):
        self.assertEqual(len(assess.route_checks()), 37)
        for name in sync.SKILLS:
            guide = (sync.ROOT / "skills" / name / "SKILL.md").read_text("utf8")
            self.assertIn("**Tools.**", guide)
            self.assertNotIn("Quick web lookup ≤4 calls.", guide)

    def test_focused_guide_keeps_critical_fallback(self):
        for skill in sync.SKILLS:
            task = dict(self.task, skill=skill)
            decision = task_plan.plan(task)
            packet = reading_plan.packet(skill, task, decision=decision)
            self.assertEqual(packet["instructions"], decision["instructions"])
            self.assertIsNone(packet["reference"])
            self.assertNotIn("instructions", reading_plan.packet(skill, task, limit=4, decision=decision))
            critical = dict(task, risk="critical")
            self.assertNotIn("instructions", task_plan.plan(critical))
            full = reading_plan.packet(skill, critical, limit=20000, decision=decision)
            self.assertIn(sync.SKILL_CHECKS[skill]["verify"], full["instructions"])
            self.assertIn("permissions", full["instructions"])

    def test_permission_cost_and_failure(self):
        retry = deepcopy(self.task)
        expensive = dict(retry["routes"][0], name="second", cost_units=1)
        retry["routes"].append(expensive)
        self.assertEqual(task_plan.plan(retry)["route"], "local-exact")
        self.assertEqual(task_plan.plan(dict(retry, failed=["local-exact"]))["route"], "second")
        self.assertEqual(number_check.execute(dict(retry, failed=["local-exact", "second"]))["status"], "checkpoint")
        self.assertEqual(number_check.execute(dict(retry, conflict=True))["status"], "resolve_conflict")
        for update in [dict(effect="write"), dict(skill="unknown"), dict(calculation="other")]:
            with self.assertRaises(ValueError):
                number_check.execute(dict(self.task, **update))
        self.assertEqual(workflow.trace(dict(self.task, denied=True))[-1]["event"], "blocked")
        self.assertEqual(workflow.trace(self.task)[-1]["status"], "unverified")

    def test_values(self):
        compute = number_check.compute
        self.assertEqual(compute("sum", ["0.1", "0.2", "-0.3"], "kg"), 0)
        self.assertEqual(str(compute("mean", [1, 0, 0], "ms", 2)), "0.33")
        self.assertEqual(str(compute("percent", [80, 111], "%", 2)), "72.07")
        self.assertEqual(str(compute("percent", [1, 8], "%", 0)), "12")
        self.assertEqual(str(compute("change_pp", [80, 111, 35, 111], "pp", 2)), "-40.54")
        for values in [[], [True], [0.3], ["NaN"], ["1e4"], ["2 + 3"]]:
            with self.assertRaises(ValueError):
                compute("sum", values, "ms")
        for metric, records, unit in [("percent", [1, 0], "%"), ("mean", [1, 1, 0], "ms"),
                                      ("change_pp", [1, 2, 2, 3], "%"), ("percent", [1, -1], "%")]:
            with self.assertRaises(ValueError):
                compute(metric, records, unit)

    def test_bound_independent_calculation(self):
        task = dict(self.task, calculation="scalar")
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            records = json.dumps(task["measurement"]["records"]).encode()
            (root/"values.json").write_bytes(records)
            fact = dict(kind="data", metric="change_pp", unit="pp", places=2, accepted=True,
                        records=dict(file="values.json", sha256=managed.digest(records)))
            review = dict(reviewer="CI", required=dict(change=fact), task_sha256=verify_result.task_digest(task))
            answer = dict(author="model", items=dict(change=dict(kind="data", metric="change_pp", unit="pp", value="40.54")))
            def check():
                payload = json.dumps(review).encode()
                (root/"review.json").write_bytes(payload)
                return verify_result.gate(answer, root/"review.json", managed.digest(payload), task=task)["pass"]
            self.assertTrue(check())
            answer["items"]["change"]["value"] = "41.10"
            self.assertFalse(check())
            answer["items"]["change"]["value"] = "40.54"
            (root/"values.json").write_bytes(b"[0, 1, 1, 1]")
            self.assertFalse(check())
            review["required"].clear()
            self.assertFalse(check())

    def test_replay(self):
        self.assertEqual(assess.report(), assess.load(assess.HERE / "report.json"))
