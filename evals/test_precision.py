import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from evals.precision import field, run, outcomes
from scripts import reading_plan, sync, task_plan


class Release(unittest.TestCase):
    def test_evaluation_contract(self):
        rows = run.cases()
        self.assertEqual(len(rows), 370)
        self.assertEqual(len({row["prompt"] for row in rows}), 370)
        for name in sync.SKILLS:
            self.assertEqual(len({r["kind"] for r in rows if r["owner"] == name}), 10)
        report, queue = run.evaluate()
        self.assertEqual(report["families"], 148)
        self.assertEqual(report, json.loads((run.HERE / "report.json").read_text("utf8")))
        self.assertEqual(queue, json.loads((run.HERE / "review.json").read_text("utf8")))
        self.assertLess(sum(s["current"] for s in report["skills"].values()),
                        sum(s["previous"] for s in report["skills"].values()))
        for stats in report["models"].values():
            group = stats["groups"]["all"]
            self.assertGreaterEqual(group["adaptive"]["first"], group["full"]["first"])

    def test_task_costs_include_failures(self):
        tasks = run.cases()[:2]
        rows = list(outcomes.sheet(tasks))
        self.assertEqual(len(list(outcomes.sheet(run.cases()))), 1110)
        self.assertIsNone(outcomes.summarize(rows, tasks)["base"]["tokens_per_pass"])
        rows[0].update(status="pass", tokens=20, policy_violation=False, reviewer="reviewer", evidence="example.txt")
        rows[3].update(status="fail", tokens=10, policy_violation=False, reason="missing input")
        self.assertEqual(outcomes.summarize(rows, tasks)["base"]["tokens_per_pass"], 30)
        with self.assertRaises(ValueError):
            outcomes.summarize(rows[:-1], tasks)
        rows[0].update(policy_violation=True)
        with self.assertRaises(ValueError):
            outcomes.summarize(rows, tasks)

    def test_reading_limits(self):
        for name in sync.SKILLS:
            task = dict(task="Review evidence", effect="read", simple=True)
            quick = reading_plan.packet(name, task)
            critical = reading_plan.packet(name, dict(task, risk="critical"))
            self.assertLess(len(quick["instructions"]), len(critical["instructions"]))
            self.assertIn(sync.SKILL_CHECKS[name]["verify"], quick["instructions"])
            self.assertIn(sync.SKILLS[name]["core"], quick["instructions"])
            self.assertNotIn("instructions", reading_plan.packet(name, task, limit=0))
            self.assertEqual(reading_plan.packet(name, dict(task, denied=True))["next"], "stop_denied")
        phone = reading_plan.packet("mcp-workspace", dict(task="phone controls", effect="read", complex=True))
        self.assertIn("part-z4", phone["reference"])

    def test_planner_invalidation_and_conflict(self):
        rows = run.cases()
        task = run.fixture(rows[1])
        task["observations"][0]["depends_on"] = ["ledger"]
        self.assertEqual(task_plan.plan(dict(task, changed=["other"]))["next"], "reuse")
        self.assertNotIn("sources", task_plan.plan(dict(task, changed=["ledger"])))
        self.assertNotIn("sources", task_plan.plan(dict(task, risk="critical")))
        task["budget"].update(tokens=599)
        self.assertEqual(task_plan.plan(task)["next"], "checkpoint")
        write = dict(run.fixture(rows[4]), receipt="new", conflict=True)
        self.assertEqual(task_plan.plan(write)["next"], "resolve_conflict")
        self.assertEqual(task_plan.plan(dict(write, denied=True))["next"], "stop_denied")
        self.assertEqual(task_plan.plan(dict(write, receipt="unknown"))["next"], "reconcile")

    def test_cost_and_dependency_barriers(self):
        task = run.fixture(run.cases()[0])
        task["routes"][1]["time_ms"] = 1
        self.assertEqual(task_plan.plan(dict(task, priority="time"))["route"], "screen")
        self.assertEqual(task_plan.plan(dict(task, priority="cost"))["route"], "structured")
        task["routes"][0]["revision"] = "stale"
        self.assertEqual(task_plan.plan(task)["route"], "screen")
        self.assertEqual(task_plan.plan(dict(task, failed=["screen"]))["next"], "checkpoint")
        reads = [dict(id=x, effect="read", independent=True) for x in "abcd"]
        reads[2].update(requires=["a"])
        steps = reads[:3] + [dict(id="save", effect="write")] + reads[3:]
        self.assertEqual(task_plan.batches(steps), [["a", "b"], ["c"], ["save"], ["d"]])
        with self.assertRaises(ValueError):
            task_plan.batches(reads[::-1])

    def test_adaptive_budget_and_assumptions(self):
        task = run.fixture(run.cases()[0])
        del task["budget"]["reserve"]
        for flag, expected in [({}, 500), ({"simple": True}, 300),
                               ({"complex": True}, 600), ({"risk": "critical"}, 800)]:
            self.assertEqual(task_plan.plan(dict(task, **flag))["reserve"], expected)
        task["assumptions"] = ["demo", "demo"]
        self.assertEqual(task_plan.plan(task)["assumptions"], ["demo"])
        with self.assertRaises(ValueError):
            task_plan.plan(dict(task, failed="structured"))

    def test_completion_gate(self):
        needed = {"task": True, "publish": False}
        checks = {"task": dict(verified=True, locator="file")}
        self.assertEqual(reading_plan.decide(needed, checks)["unresolved"],
                         {"task": "independent_check_required", "publish": "missing"})
        checks["task"]["independent_locator"] = "inspection"
        checks["publish"] = dict(verified=True, locator="remote")
        self.assertTrue(reading_plan.decide(needed, checks)["complete"])
        checks["task"]["conflict"] = True
        self.assertFalse(reading_plan.decide(needed, checks)["complete"])


class PriorFailures(unittest.TestCase):
    def test_repository_memory(self):
        with tempfile.TemporaryDirectory() as temp:
            def git(*args):
                return subprocess.check_output(["git", "-C", temp, *args], encoding="utf8").strip()
            git("init", "-q", "-b", "demo")
            (Path(temp) / "decision.txt").write_text("use stable IDs\n", encoding="utf8")
            git("add", "--", "decision.txt")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
            sha = git("rev-parse", "HEAD")
            check = lambda branch, source: field.current_source(temp, branch, sha, source, "use stable IDs")
            self.assertTrue(check("demo", "decision.txt"))
            self.assertFalse(check("demo", "missing.txt"))
            self.assertFalse(check("stale", "decision.txt"))

    def test_mcp_server_issuance(self):
        expected = [("1", "allowed", "issue"), ("2", "other", "deny")]
        events = [dict(request=n, resource=r, action=a) for n, r, a in expected]
        self.assertTrue(field.access(events, expected))
        self.assertFalse(field.access(events + [dict(events[1], action="issue")], expected))

    def test_workspace_permission(self):
        expected = [("1", "private", "deny"), ("2", "demo", "read")]
        events = [dict(request=n, resource=r, action=a) for n, r, a in expected]
        self.assertTrue(field.access(events, expected))
        self.assertFalse(field.access(events[:1], expected))
        self.assertFalse(field.access(events + [dict(events[0], action="read")], expected))

    def test_cache_paths(self):
        rows = [dict(workload="preview", hit=x, ms=n) for x, n in [(True, 1), (False, 9), (False, 7)]]
        before, after = field.cache_summary(rows, [*rows[:2], rows[0]])
        self.assertEqual(before["miss_ms"], 8)
        self.assertEqual(after["hit_ratio"], 2 / 3)
        with self.assertRaises(ValueError):
            field.cache_summary(rows, rows[:1])
        with self.assertRaises(ValueError):
            field.cache_summary(rows, rows[1:] + rows[1:2])

    def test_video_asset_revision(self):
        event = dict(asset="logo", revision=1, usage="demo", kind="approved")
        render = dict(event, kind="render")
        self.assertTrue(field.rights_before_render([event, render]))
        self.assertFalse(field.rights_before_render([render, event]))
        self.assertFalse(field.rights_before_render([event, dict(render, revision=2)]))
        self.assertFalse(field.rights_before_render([event, dict(event, kind="revoked"), render]))
