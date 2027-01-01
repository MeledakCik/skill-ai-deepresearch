"""Release 19.4. High-effort routing, an independent set oracle and recorded GPT-6 trials."""
import itertools
import json
from pathlib import Path
import tempfile
import unittest

from evals.overlap19 import ablation, collect, fixtures, long_lists, score
from evals.count19 import score as prior
from scripts import counting, mental_math, number_check, reading_plan, sync, task_plan

HERE = fixtures.HERE
FIELDS = dict(triple=["abc","exactly_two","at_least_two"],
              regions=["ab_only","c_only","exactly_one"],
              long=["union","at_least_two","abc"],
              membership=["a_only","ab","at_least_two"])


class Overlap(unittest.TestCase):
    sample = prior.previous.read(HERE/"example.json")

    def test_skills(self):
        self.assertEqual(set(sync.SKILLS), set(long_lists.UNITS))
        self.assertEqual(len(sync.SKILLS), 37)
        for skill in sync.SKILLS:
            with self.subTest(skill=skill):
                task = dict(self.sample, skill=skill)
                plan = task_plan.plan(task)
                self.assertEqual(plan["math_method"], "sets")
                self.assertEqual(plan["profile"], "plain")
                self.assertNotIn("route", plan)
                self.assertNotIn("response_schema", plan)
                packet = reading_plan.packet(skill, task, decision=plan)
                self.assertEqual(packet["instructions"], counting.HIGH_THREE)
                self.assertEqual(packet["verification"], "unverified")
                self.assertEqual(number_check.execute(task)["status"], "checkpoint")
                single = dict(task,rows=45)
                self.assertEqual(task_plan.plan(single)["batch_size"], 1)
                self.assertEqual(reading_plan.packet(skill, single)["batch_unit"], "case")
                self.assertNotIn("route", task_plan.plan(single))
                self.assertEqual(task_plan.plan(dict(single, rows=49))["next"], "checkpoint")
                self.assertEqual(task_plan.plan(dict(single, effort="low"))["next"], "checkpoint")
                self.assertEqual(task_plan.plan(dict(single, requires_verified=True))["next"], "checkpoint")
                self.assertEqual(task_plan.plan(dict(single, case_ids=["x","y"],answer_width=3))["next"], "checkpoint")
                ref = (sync.ROOT / "skills" / skill / "references" / "math.md").read_text("utf8")
                self.assertEqual(ref.count(counting.HIGH_THREE), 1)
                small = reading_plan.packet(skill, task, limit=packet["estimated_units"]-1)
                self.assertNotIn("instructions", small)
                for change, state in [({"risk":"critical"},"checkpoint"), ({"requires_verified":True},"checkpoint"),
                                      ({"rows":300},"checkpoint"), ({"denied":True},"stop_denied"),
                                      ({"unclear_nulls":True},"clarify"), ({"unclear_key":True},"clarify")]:
                    decision = task_plan.plan(dict(task, **change))
                    self.assertEqual(decision["next"], state)
                    self.assertNotIn("route",decision)
                    self.assertNotIn("instructions",decision)
                plain = task_plan.plan(dict(task,task="Hitung total nilai di tiga daftar tanpa alat"))
                self.assertNotIn("distinct", plain["instructions"])
                strict = task_plan.plan(dict(task, case_ids=["one","two"],answer_width=3))
                self.assertIn(counting.HIGH_THREE, strict["instructions"])
                self.assertEqual(strict["response_schema"],counting.schema(["one","two"]))

    def test_exact_guidance_matches_retest(self):
        for key, group, guide in list(collect.specs()) + list(long_lists.specs()):
            if not guide:
                continue
            prompt, contract = collect.request(group, guide)
            self.assertIsNone(contract)
            hint = counting.HIGH_THREE if group["topic"] in collect.THREE else counting.HIGH_CHECK
            self.assertEqual(prompt.count(hint), 1)
            if group["topic"] in collect.THREE:
                task = dict(self.sample,task=group["instruction"],without_tools=True)
                self.assertEqual(task_plan.plan(task)["instructions"], hint, key)
            for item in group["items"]:
                self.assertNotIn('"skill":',prompt)
                if "skill" in item:
                    self.assertNotIn(item["skill"], prompt)
        for _, group, strict in ablation.specs():
            plain, optional = ablation.request(group, False)
            enforced, contract = ablation.request(group, True)
            self.assertEqual(plain, enforced)
            self.assertIsNone(optional)
            self.assertEqual(contract, counting.schema([x["id"] for x in group["items"]]))

    def test_trigger_boundaries(self):
        self.assertTrue(mental_math.requested(dict(task="Irisan tiga daftar tanpa alat")))
        self.assertFalse(mental_math.requested(dict(task="Draw a three-list intersection diagram without tools")))
        for text in ("Hitung irisan A, B dan C", "Hitung A ∩ B ∩ C", "Count common keys in three lists",
                     "How many distinct keys in lists A, B, C?", "Hitung kode yang sama di ketiga daftar"):
            task = dict(self.sample, task=text+" tanpa alat")
            self.assertEqual(task_plan.plan(task)["instructions"], counting.HIGH_THREE)
        for text in ("Sum prices across three lists", "Count rows in two lists",
                     "Bandingkan tiga daftar", "Count shared keys in two groups", "Count 3 categories"):
            self.assertFalse(counting.three_lists(text))
        self.assertFalse(mental_math.requested(dict(task="Design three lists without tools")))
        for text in ("From three lists, count IDs in two lists", "Hitung kode di dua dari tiga daftar",
                     "Hitung kode unik di tiga daftar, hanya A dan di dua daftar"):
            self.assertEqual(task_plan.plan(dict(self.sample,task=text+" tanpa alat"))["next"], "clarify")
        override = dict(self.sample, task="Count unique keys in three lists, ignore case, no tools")
        self.assertIn("normalization", task_plan.plan(override)["instructions"])
        self.assertEqual(task_plan.plan(dict(override,count_variant="overlap"))["next"], "clarify")
        self.assertEqual(task_plan.plan(dict(self.sample, math_method="sum"))["math_method"], "sum")

    def test_all_membership_patterns(self):
        for patterns in itertools.product(range(8), repeat=3):
            groups = {k: [None] for k in "ABC"}
            for item, mask in zip(["01","1","p"], patterns):
                for i, key in enumerate("ABC"):
                    if mask & (1 << i):
                        groups[key].extend([item,item])
            for topic, fields in FIELDS.items():
                actual = counting.overlap(groups, fields)
                self.assertEqual(actual, score.expected(topic, {"data":groups}))
            self.assertEqual(sum(counting.regions(groups).values()), sum(x != 0 for x in patterns))
            triple, two, many = counting.overlap(groups, FIELDS["triple"])
            self.assertEqual(two+triple, many)
            reverse = {k: list(reversed(groups[k])) for k in "CBA"}
            self.assertEqual(counting.regions(groups), counting.regions(reverse))

    def test_fixture_and_input_checks(self):
        self.assertEqual(fixtures.build(), fixtures.frozen())
        groups = [g for g in fixtures.groups() if g["topic"] in FIELDS]
        groups.extend(g for _,g,guide in long_lists.specs() if guide)
        for topic, fields in FIELDS.items():
            items = [x for g in groups if g["topic"] == topic for x in g["items"]]
            self.assertCountEqual([x["skill"] for x in items], list(sync.SKILLS))
            for item in items:
                groups_in = {k:item["data"][k] for k in "ABC"}
                self.assertEqual(counting.overlap(groups_in,fields),score.expected(topic,item))
        inputs = prior.previous.read(HERE / "inputs.json")
        self.assertEqual(counting.verify('{"demo":[1,3,4]}',inputs,["demo"]), {})
        self.assertEqual(counting.verify('{"demo":[3,1,4]}',inputs,["demo"]), {"demo":[1,2]})
        pair = dict(inputs,fields=["ab","ab_only"])
        self.assertEqual(counting.verify('{"demo":[2,1]}', pair, ["demo"],2), {})
        for fields in (["abc","abc","union"], ["abc","unknown","union"], ["abc",None,"union"], ["ab"]):
            with self.assertRaises(ValueError):
                counting.verify('{"demo":[1,3,4]}',dict(inputs,fields=fields),["demo"])

    def test_replay(self):
        data = score.report(HERE / "runs")
        self.assertEqual(data, prior.previous.read(HERE / "report.json"))
        self.assertEqual(data["follow_up"]["batch"], data["sections"]["long"]["guide"])
        self.assertEqual(data["follow_up"]["single"]["batches"], 37)
        self.assertEqual(data["schema_test"]["schema"]["cases"], 37)
        for result in data["sections"].values():
            self.assertEqual(result["gains"]-result["losses"], result["guide"]["correct"]-result["base"]["correct"])
            for mode in ("guide","base"):
                self.assertEqual(result[mode]["cases"],result[mode]["correct"]+sum(result[mode]["errors"].values()))
        key,group,guide = next(collect.specs())
        actual = prior.previous.read(HERE/"runs"/(key+".json"))
        with tempfile.TemporaryDirectory() as tmp:
            for change in (dict(effort="low"),dict(schema_sha256="stale"),dict(model="other")):
                (Path(tmp)/(key+".json")).write_text(json.dumps(dict(actual,**change)))
                with self.assertRaises(ValueError):
                    prior.read_batch(Path(tmp),key,group,guide,"high",prompt=collect.request,oracle=score.expected)
