from copy import deepcopy
import unittest

from evals.foundation import run
from scripts import sync, task_plan


class FoundationTests(unittest.TestCase):
    def test_scenarios_and_distribution(self):
        data = run.report()
        self.assertEqual(data, run.read(run.HERE / "report.json"))
        self.assertEqual(len(data["skills"]), 37)
        self.assertEqual(data["controls"], 370)
        planner = (sync.ROOT / "scripts/task_plan.py").read_text(encoding="utf8")
        for skill, item in data["skills"].items():
            self.assertEqual(item["controls"], 10)
            source = (sync.ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf8")
            for directory in ("skills", *sync.NATIVE_DIRS):
                folder = sync.ROOT / directory / skill
                self.assertEqual((folder / "SKILL.md").read_text(encoding="utf8"), source)
                if skill in ("mcp-workspace", "token-efficiency"):
                    self.assertEqual((folder / "scripts/task_plan.py").read_text(encoding="utf8"), planner)

    def test_record_schema(self):
        self.assertEqual(run.compare({"x": True}, {"x": 1}), {"x": "invalid"})
        self.assertEqual(run.compare({"x": 1}, {"extra": 1}), {"record": "invalid"})
        self.assertEqual(run.compare({"x": 1}, []), {"record": "invalid"})


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.data = deepcopy(task_plan.EXAMPLE)

    def test_reuse_needs_same_goal_revision_scope_and_evidence(self):
        memo = dict(scope=self.data["scope"], revision="r2", task=self.data["task"],
                    verified=True, covers_task=True, source="report:2")
        self.data["observations"] = [memo, memo]
        self.assertEqual(task_plan.plan(self.data)["sources"], ["report:2"])
        self.assertNotIn("sources", task_plan.plan(dict(self.data, conflict=True)))
        for change in [dict(scope="other"), dict(revision="r1"), dict(verified=False),
                       dict(covers_task=False), dict(task="different")]:
            self.data["observations"] = [{**memo, **change}]
            self.assertEqual(task_plan.plan(self.data)["route"], "structured")

    def test_reserve_time_and_cost_limits(self):
        for change in [dict(reserve=1601), dict(time_ms=1199), dict(cost_units=5)]:
            task = dict(self.data, budget={**self.data["budget"], **change})
            self.assertEqual(task_plan.plan(task)["next"], "checkpoint")
        self.data["budget"].update(reserve=1600, time_ms=1200, cost_units=6)
        self.assertEqual(task_plan.plan(self.data)["remaining_before_reserve"], 0)

    def test_route_selection(self):
        self.data["routes"].reverse()
        self.assertEqual(task_plan.plan(self.data)["route"], "structured")
        for change in [dict(allowed=False), dict(verifiable=False), dict(effect="write")]:
            task = deepcopy(self.data)
            task["routes"][1].update(change)
            self.assertEqual(task_plan.plan(task)["route"], "screen")
            task["routes"][0].update(allowed="yes")
            self.assertEqual(task_plan.plan(task)["next"], "checkpoint")

    def test_receipt_before_retry(self):
        self.data.update(effect="write", operation="op1")
        self.data["routes"][0].update(effect="write")
        for state, expected in [(None, "reconcile"), ("unknown", "reconcile"),
                                ("confirmed", "verify_receipt"), ("new", "confirm_scope"),
                                ("absent", "review_retry")]:
            self.assertEqual(task_plan.plan(dict(self.data, receipt=state))["next"], expected)
        self.data.update(receipt="absent", idempotent=True)
        self.assertEqual(task_plan.plan(self.data)["next"], "confirm_scope")
        self.data.update(approved=True)
        self.assertEqual(task_plan.plan(self.data)["next"], "confirm_current_state")

    def test_reject_invalid_units(self):
        for amount in [-1, True, None, "100", 0.5]:
            self.data["budget"]["tokens"] = amount
            with self.assertRaises(ValueError):
                task_plan.plan(self.data)
