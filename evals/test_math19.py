from copy import deepcopy
import json
import unittest

from evals.math19 import calibration, collect, context, controls, domain, score, suite
from scripts import mental_math, number_check, reading_plan, router, task_plan, workflow, sync, tool_policy


class ManualArithmetic(unittest.TestCase):
    def setUp(self):
        self.sample = score.read(suite.HERE / "example.json")

    def test_no_tool_recovery_plan(self):
        task = self.sample
        plan = task_plan.plan(task)
        self.assertEqual(plan["fields"], ["cost", "net"])
        self.assertEqual(plan["verification"], "unverified")
        self.assertEqual(plan["math_method"], "balance")
        self.assertNotIn("route", plan)
        self.assertEqual(workflow.trace(task)[-1]["status"], "unverified")
        self.assertNotIn("325", json.dumps(workflow.trace(task)))
        self.assertEqual(number_check.execute(task)["status"], "checkpoint")
        self.assertEqual(number_check.execute(dict(task, denied=True))["status"], "stop_denied")
        task["field_review"]["attempt"] = 1
        self.assertEqual(task_plan.plan(task)["next"], "checkpoint")
        task["field_review"]["checks"]["cost"] = "match"
        self.assertEqual(task_plan.plan(task)["next"], "await_review")
        task["revision"] = "r2"
        self.assertEqual(task_plan.plan(task)["next"], "checkpoint")

    def test_independent_checks_and_dependencies(self):
        cases = [{"name": "x", "after": ["y"]}, {"name": "x; print(0)"}, {"name": "cost"}]
        for item in cases:
            task = deepcopy(self.sample)
            task["result_fields"].append(item)
            with self.assertRaises(ValueError):
                task_plan.plan(task)
        for changes in [dict(failed=["previous"]), dict(complex=True), dict(requires_verified=True),
                        dict(risk="critical"), dict(rows=61)]:
            self.assertEqual(task_plan.plan(dict(self.sample, **changes))["next"], "checkpoint")
        for changes in [dict(rows=True), dict(math_method="invalid"), dict(math_profile="bad"),
                        dict(without_tools="false")]:
            with self.assertRaises(ValueError):
                task_plan.plan(dict(self.sample, **changes))
        self.assertEqual(task_plan.plan(dict(self.sample, denied=True))["next"], "stop_denied")
        self.assertEqual(reading_plan.packet("business-intelligence", self.sample, 3)["next"], "checkpoint")

    def test_ambiguity_and_routing(self):
        for text in ["Hitung 1.000 + 5", "Divide 45 / 0", "Hitung 1 dibagi 0", "Compute 100 ÷ 0.00"]:
            self.assertEqual(task_plan.plan(dict(self.sample, task=text))["next"], "clarify")
        self.assertEqual(task_plan.plan(dict(self.sample, task="Hitung 1.000 + 5",locale="id-ID"))["next"], "draft")
        self.assertEqual(mental_math.operation(dict(task="Hitung 25% dari 650")), "ratio")
        self.assertEqual(mental_math.operation(dict(task="Divide total by count of units")), "division")
        self.assertTrue(mental_math.requested(dict(task="Hitung rata-rata tanpa alat")))
        self.assertFalse(mental_math.requested(dict(task="Describe an editor without tools")))
        plan = router.handoffs(["academic-writing", "document-intelligence", "research-data-analysis"])
        self.assertEqual(list(plan[-1]["inputs"]), ["research-data-analysis"])
        self.assertEqual(list(plan[1]["inputs"]), ["document-intelligence"])
        self.assertEqual(plan[0]["inputs"], {})

    def test_matrix_and_opt_in(self):
        result = controls.check()
        self.assertEqual(len(result), 37)
        self.assertEqual(sum(row["checks"] for row in result.values()), 1110)
        task = dict(self.sample, model="gpt-6-luna")
        self.assertEqual(task_plan.plan(task)["profile"], "compact")
        self.assertEqual(task_plan.plan(dict(task,math_profile="experiment"))["profile"], "audit")

    def test_selective_loading(self):
        evidence = context.counts()
        self.assertEqual(evidence, score.read(suite.HERE / "context.json"))
        for mode in ("quick", "standard"):
            self.assertLess(evidence["current"][mode], evidence["previous"][mode])
        for name in sync.SKILLS:
            task = dict(task="Review evidence", effect="read")
            short = reading_plan.packet(name, task)["instructions"]
            numeric = reading_plan.packet(name, dict(task, task="Calculate percentage"))["instructions"]
            self.assertNotIn("metadata:\n  author:", short)
            self.assertNotIn(tool_policy.NUMERICAL_CHECKS[name], short)
            self.assertIn(tool_policy.NUMERICAL_CHECKS[name], numeric)
            self.assertIn(sync.SKILL_CHECKS[name]["verify"], short)
            self.assertIn("permissions", short)

    def test_frozen_sequences(self):
        pairs = list(collect.requests())
        self.assertEqual(len(pairs), 99)
        self.assertEqual(suite.build(), suite.load())
        groups = suite.load()
        unique = {x["id"] for g in groups for x in g["items"]}
        self.assertEqual(len(unique), 504)
        self.assertEqual(sum(len(g["items"]) for g in groups if g["split"] == "reserved"), 72)
        for i in range(0, 90, 2):
            _, first, cond = pairs[i]
            _, second, other = pairs[i+1]
            self.assertEqual(first, second)
            self.assertNotEqual(cond, other)
            self.assertFalse({"answer","expected","result"} & first.keys())
        self.assertEqual(set(suite.RESERVED) & {g["topic"] for g in groups if g["split"] != "reserved"}, set())

    def test_expected(self):
        for topic, values, wanted in [
            ("ranks", [[1,1],[3,0],[0,2]], [1,1,1]),
            ("distinct", [[2,2,1],[2,3,5]], [1,2,1]),
            ("ceil", [0,1,6,7], [14,3,2]), ("ratio", [80,40], [-40,-50,60]),
            ("net", [[0,11],[4,2]], [4,13,-9]), ("time", [1,3,5], [3785,63,5]),
            ("cut", [101,100,100,0], [1,2,1]), ("locale", ["1.000,08","4.553,44"], [100008,455344,555352]),
            ("mean", [3,5,4,0,3], [15,3,3]), ("stock", [53,8,2], [16,37,4]),
            ("weighted", [[10,3],[6,1]], [4,36,9])]:
            self.assertEqual(score.expected(topic, values), wanted)
        for group in suite.load():
            for item in group["items"]:
                values = score.expected(group["topic"], item["data"])
                self.assertTrue(len(values)==3 and all(type(v) is int for v in values))

    def test_blind_marks(self):
        for answer, cause in [(None, "invalid"), ([1,-2,3], "sign"), ([1,3,2], "permutation"),
                              ([1,1,3], "off_by_one"), ([1,8,3], "one_field"), ([2,9,5], "multiple_fields")]:
            self.assertEqual(score.classify([1,2,3], answer)[1], cause)
        with self.assertRaises(ValueError):
            score.classify([1,2,3], [True,2,3])
        with self.assertRaises(ValueError):
            calibration.parse('{"a":[1,2,3,101]}', ["a"])
        with self.assertRaises(ValueError):
            calibration.parse('{"a":[1,2,3,99],"a":[1,2,3,0]}', ["a"])
        self.assertEqual(calibration.parse('{"a":[1,2,3,80]}', ["a"])["a"][-1],80)

    def test_per_skill_exercise(self):
        self.assertEqual(domain.TASKS.keys(), sync.SKILLS.keys())
        groups = list(domain.cases())
        for guided in (True, False):
            names = [x["id"] for _, group, flag in groups if guided == flag for x in group["items"]]
            self.assertCountEqual(names, list(sync.SKILLS))
        for name, (prompt, expected) in domain.TASKS.items():
            self.assertTrue(prompt.strip() and len(expected) == 3 and all(type(n) is int for n in expected))
        self.assertEqual(domain.replay(suite.HERE / "domain-runs"), score.read(suite.HERE / "domain.json"))

    def test_report_and_regression_guard(self):
        data = score.report(suite.HERE / "runs")
        frozen = score.read(suite.HERE / "report.json")
        self.assertEqual(data, frozen)
        self.assertEqual(score.regression(data, frozen), [])
        data["runs"][0]["split"]["reserved"]["guide"]["fields"] -= 1
        self.assertEqual(score.regression(data, frozen), [["gpt-5.6-luna", "reserved", "fields"]])
        data["cases_sha256"] = "changed"
        with self.assertRaises(ValueError):
            score.regression(data, frozen)
        proof = score.read(suite.HERE / "calibration.json")
        self.assertEqual(len(proof["cases_sha256"]),64)
        for item in proof["runs"]:
            self.assertTrue(item["attempts"] == 72 and 0 <= item["correct"] <= item["valid"] <= 72)
            self.assertTrue(0 <= item["high_confidence_errors"] <= item["valid"] - item["correct"])
