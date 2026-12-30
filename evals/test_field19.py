import json
import sqlite3
import tempfile
from pathlib import Path
import unittest

from evals.field19 import queries, run, score


class FieldEvidence(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(score.summary(), json.loads((score.HERE / "report.json").read_bytes()))
        groups = json.loads((score.HERE / "cases.json").read_bytes())
        self.assertEqual(len(groups), 6)
        for group in groups:
            self.assertEqual(len({str(x["data"]) for x in group["items"]}), 18)
            self.assertEqual(len({x["source"] for x in group["items"]}), 18)
        self.assertEqual(len({x["id"] for g in groups for x in g["items"]}), 108)

    def test_answers_are_exact(self):
        complete = {"type": "turn.completed", "usage": {"input_tokens": 7, "output_tokens": 4}}
        def parse(text):
            return run.extract([{"type": "item.completed", "item": {"type": "agent_message", "text": text}},
                                complete], ["q"])["status"]
        self.assertEqual(parse('{"q":[0,1,-1]}'), "ok")
        for bad in ['{"q":[true,1,1]}', '{"q":[1,2,3],"q":[1,2,3]}', '{"q":[1,2]}', '{}', "error"]:
            self.assertEqual(parse(bad), "invalid")
        self.assertEqual(run.extract([{"type": "item.started", "item": {"type": "command_execution"}},
                                      complete], [])["status"], "policy")

    def test_checks_are_independent(self):
        self.assertEqual(score.expected("ci", [["a", "failure", 3], ["b", "skipped", 2]]), [3, 0, 1])
        self.assertEqual(score.expected("diff", [[1, 6], [0, 2]]), [9, -7, 2])
        self.assertEqual(score.expected("deps", {"a": ["b", "c"], "b": ["c"]}), [2, 1, 1])
        self.assertEqual(score.expected("zip", [["LICENSE", 10, 1], ["x", 8, 4]]), [8, 4, 0])
        self.assertEqual(score.expected("budget", [["x", 2], ["y", 1], ["SKILL.md", 4]]), [2, 4, 3])
        self.assertEqual(score.expected("pairs", [[0, 0], [1, 1], [0, 2], [1, 2], [3, 1]]), [1, 1, 1])

    def test_read_only_sql(self):
        data = [[1, 3]]
        self.assertEqual(queries.query("pairs", data, "SELECT count(*), sum(a), sum(b) FROM ranks"), [1, 1, 3])
        self.assertEqual(queries.query("pairs", data, "WITH picked AS (SELECT DISTINCT a FROM ranks) "
                                       "SELECT (SELECT count(*) FROM picked), 1, 3"), [1, 1, 3])
        for query in ["DELETE FROM ranks", "SELECT 1,2,3; DELETE FROM ranks", "SELECT random(),1,2",
                      "SELECT name, type, 1 FROM sqlite_master", "SELECT count(*),1,2 FROM sqlite_schema",
                      "WITH RECURSIVE a(x) AS (SELECT 1) SELECT * FROM a"]:
            with self.assertRaises((sqlite3.Error, ValueError)):
                queries.query("pairs", data, query)

    def test_missing_snapshot_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                score.evaluate(Path(directory))
