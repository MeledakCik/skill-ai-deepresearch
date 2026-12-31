import json
from pathlib import Path
import tempfile
import unittest

from evals.count19 import collect, fixtures, score
from evals.math19 import score as old
from scripts import counting, mental_math, number_check, reading_plan, sync, task_plan


class CountingTests(unittest.TestCase):
    sample = old.read(fixtures.HERE / "example.json")

    def test_each_skill_without_tools(self):
        for name in sync.SKILLS:
            for text, method in [
                ("Hitung kode unik tanpa alat", "sets"),
                ("How many active rows are at least 3 without tools?", "classify"),
            ]:
                with self.subTest(name=name, method=method):
                    task = dict(self.sample, task=text, skill=name)
                    del task["count_variant"]
                    plan = task_plan.plan(task)
                    packet = reading_plan.packet(name, task, decision=plan)
                    self.assertEqual(plan["math_method"], method)
                    self.assertNotIn("route", plan)
                    self.assertEqual(number_check.execute(task)["status"], "checkpoint")
                    self.assertEqual(packet["instructions"], counting.RULES[method] + " " + counting.FORMAT)
                    self.assertEqual(packet["response_schema"], counting.schema(["ujiA"]))
                    self.assertEqual(packet["verification"], "unverified")
                    self.assertEqual(reading_plan.packet(name, task, packet["estimated_units"]-1)["next"], "checkpoint")
                    for change, outcome in [({"unclear_key": True}, "clarify"),
                                            ({"unclear_bounds": True}, "clarify"),
                                            ({"unclear_nulls": True}, "clarify"),
                                            ({"risk": "critical"}, "checkpoint"),
                                            ({"denied": True}, "stop_denied")]:
                        packet = reading_plan.packet(name, dict(task, **change))
                        self.assertEqual(packet["next"], outcome)
                        self.assertNotIn("response_schema", packet)
                        self.assertNotIn("instructions", packet)

    def test_variants_and_opt_in(self):
        for text, method, variant in [
                ("Hitung seri dan menang", "classify", "compare"),
                ("Count neither", "classify", "exclusive"),
                ("Hitung anggota bersama per induk", "sets", "grouped"),
                ("Count unique keys only on left", "sets", "two_sets")]:
            minimal = dict(task=text, effect="read", without_tools=True)
            out = mental_math.draft(minimal, "standard", 300)
            self.assertEqual(out["math_method"], method)
            self.assertIn(counting.RULES[variant], out["instructions"])
            self.assertNotIn("response_schema", out)
            self.assertNotIn("JSON", out["instructions"])
        for changes in [dict(result_fields=[]), dict(answer_width=None), dict(math_profile="audit"),
                        dict(count_variant="compare"), dict(case_ids=["a","a"])]:
            with self.assertRaises(ValueError):
                task_plan.plan(dict(self.sample, **changes))
        self.assertFalse(mental_math.requested(dict(task="Draw a unique icon without tools")))
        valid = task_plan.plan(self.sample)
        self.assertEqual(valid["profile"], "checked")
        self.assertIn(counting.RULES["membership"], valid["instructions"])
        self.assertEqual(task_plan.plan(dict(self.sample, case_ids=["a","b"]))["next"], "checkpoint")
        with self.assertRaises(ValueError):
            task_plan.plan(dict(self.sample, answer_width=2))
        too_small = dict(self.sample["budget"], tokens=valid["reserve"] + valid["estimated_units"] - 1)
        self.assertEqual(task_plan.plan(dict(self.sample, budget=too_small))["next"], "checkpoint")

    def test_format_and_identity(self):
        with self.assertRaises(ValueError):
            mental_math.requested(dict(task="Draw a key", case_ids=["a"]))
        for ids in [[], ["x","x"], ["x",1], [""], ["x y"], ["+"]]:
            with self.assertRaises(ValueError):
                counting.schema(ids)
        for n in (True, 0, 33, -1, 2.0):
            with self.assertRaises(ValueError):
                counting.schema(["a"], n)
        for raw in ['{"a":[0,1,true]}', '{"a":[0,1,2.0]}', '{"a":[0,null,2]}', '{"a":[1,2]}',
                    '{"a":[1,2,3],"a":[1,2,3]}', '{}', '[]', '{"a":[1,2,3],"b":[]}', 'plain']:
            with self.assertRaises(ValueError):
                counting.parse(raw, ["a"])
        row = counting.parse('{"A":[0,-1],"a":[1,2]}', ["a","A"], 2)
        self.assertEqual(list(row), ["a","A"])
        self.assertEqual(row["A"], [0,-1])

    def test_high_effort_keeps_explicit_requests(self):
        high = dict(self.sample, model="gpt-6-luna", effort="high")
        for skill in sync.SKILLS:
            task = dict(high, skill=skill)
            self.assertEqual(task_plan.plan(task)["profile"], "checked")
            for key in ("case_ids", "answer_width", "count_variant"):
                del task[key]
            result = task_plan.plan(task)
            self.assertEqual(result["profile"], "plain")
            self.assertNotIn("response_schema", result)
            self.assertNotIn("JSON", result["instructions"])
            self.assertEqual(task_plan.plan(dict(task, effort="low"))["profile"], "compact")
            self.assertEqual(task_plan.plan(dict(task, result_fields=[{"name":"unique"}]))["fields"], ["unique"])
            self.assertEqual(task_plan.plan(dict(task, requires_verified=True))["next"], "checkpoint")

    def test_reject_unexpected_events_and_partial_batches(self):
        valid = dict(type="item.completed", item=dict(type="agent_message", text='{"a":[0,1,2]}'))
        finish = dict(type="turn.completed", usage={"input_tokens":12, "output_tokens":8})
        self.assertEqual(collect.extract([valid, finish], ["a"])["status"], "ok")
        for kind in ("error", "command_execution", "mcp_tool_call"):
            record = collect.extract([dict(type="item.started", item=dict(type=kind)), valid, finish], ["a"])
            self.assertEqual(record["unexpected"], [kind])
            self.assertEqual(record["status"], "policy")
            self.assertEqual(record["answers"], {})
        self.assertEqual(collect.extract([valid, finish], ["a", "b"])["status"], "invalid")
        self.assertEqual(collect.extract([valid], ["a"])["status"], "incomplete")

    def test_recompute(self):
        inputs = old.read(fixtures.HERE / "inputs.json")
        self.assertEqual(counting.verify('{"ujiA":[2,1,2]}', inputs, ["ujiA"]), {})
        self.assertEqual(counting.verify('{"ujiA":[2,2,1]}', inputs, ["ujiA"]), {"ujiA":[2,3]})
        case = dict(method="bands", lower=1, upper=1,
                    cases={"a":[[True,0],[True,1],[True,1],[True,2],[True,None],[False,2]]})
        self.assertEqual(counting.verify('{"a":[1,2,1]}', case, ["a"]), {})
        for changes in [dict(lower=2), dict(lower=True), dict(cases={"b":[]}),
                        dict(cases={"a":[[1,1]]}), dict(cases={"a":[[True,True]]}), dict(other=1)]:
            with self.assertRaises(ValueError):
                counting.verify('{"a":[1,2,1]}', dict(case, **changes), ["a"])
        for groups in [dict(A=[], B=[]), dict(A=[1],B=[],C=[]), dict(A="key",B=[],C=[])]:
            with self.assertRaises(ValueError):
                counting.membership(groups)

    def test_frozen_keys(self):
        self.assertEqual(fixtures.generate(), fixtures.frozen())
        for topic in ("limits","membership"):
            items = [item for group in fixtures.frozen() if group["topic"] == topic for item in group["items"]]
            self.assertCountEqual([x["skill"] for x in items], list(sync.SKILLS))
            for item in items:
                check = counting.bands(item["data"], 0, 3) if topic == "limits" else counting.membership(item["data"])
                self.assertEqual(score.expected(topic, item), check)

    def test_replay(self):
        root = fixtures.HERE / "runs"
        evidence = score.report(root)
        self.assertEqual(evidence, old.read(fixtures.HERE / "report.json"))
        for row in evidence["runs"]:
            for pair in row["sections"].values():
                self.assertEqual(pair["gains"]-pair["losses"], pair["guide"]["correct"]-pair["base"]["correct"])
                for name in ("base", "guide"):
                    self.assertLessEqual(pair["comparable"][name], pair[name]["correct"])
                    self.assertLessEqual(pair[name]["valid"]+pair[name]["rejected"], pair[name]["batches"])
        for group in evidence["follow_up"].values():
            self.assertEqual(group["single"]["batches"], 37)
        key, group, guided = next(collect.specs())
        path = root / "high" / (key + ".json")
        with tempfile.TemporaryDirectory() as tmp:
            for change in [dict(model="other"), dict(status="policy"), dict(prompt_sha256="stale"),
                           dict(schema_sha256="extra"), dict(answers={}), dict(usage=None)]:
                (Path(tmp)/path.name).write_text(json.dumps(dict(old.read(path), **change)))
                with self.assertRaises(ValueError):
                    score.read_batch(Path(tmp), key, group, guided, "high")
