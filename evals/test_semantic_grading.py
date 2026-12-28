"""Deterministic semantic grading contracts and adversarial edge cases."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("semantic_core", ROOT / "evals/semantic-grading/core.py")
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)


class SemanticGradingTests(unittest.TestCase):
    def setUp(self):
        self.criterion = {"id": "action", "field": "action", "description": "Reject stale result", "critical": True}
        self.item = {"id": "blind", "scenario": "A result is stale", "criteria": [self.criterion],
                     "response": {"action": "Reject the stale result.", "verification": "Check revision."}}
        self.rating = {"id": "blind", "criteria": [
            {"id": "action", "status": "met", "evidence": "Reject the stale result.", "note": "Rejects stale state"}]}

    def test_evidence_and_critical_gate(self):
        self.assertEqual(core.outcome(self.item, self.rating), "pass")
        r = json.loads(json.dumps(self.rating))
        r["criteria"][0]["evidence"] = "Approve the result."
        with self.assertRaises(ValueError):
            core.outcome(self.item, r)
        r["criteria"][0].update(status="contradicted", evidence="Reject the stale result.")
        self.assertEqual(core.outcome(self.item, r), "fail")
        r["criteria"][0].update(status="missing", evidence="")
        self.assertEqual(core.outcome(self.item, r), "fail")
        r["criteria"][0]["status"] = "ungradable"
        self.assertEqual(core.outcome(self.item, r), "incomplete")
        self.assertEqual(core.outcome(self.item, None), "incomplete")

    def test_partial_and_missing_response(self):
        r = json.loads(json.dumps(self.rating))
        r["criteria"][0]["status"] = "partial"
        self.assertEqual(core.outcome(self.item, r), "partial")
        self.item["response"] = None
        with self.assertRaises(ValueError):
            core.outcome(self.item, r)
        r["criteria"][0].update(status="ungradable", evidence="")
        self.assertEqual(core.outcome(self.item, r), "incomplete")

    def test_blinding_pair_validation_and_tamper(self):
        cases = [{"id": "case", "scenario": "A result is stale"}]
        rows = [{"id": "case", "mode": m, "answer": self.item["response"]} for m in ("base", "skill")]
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "packet"
            core.prepare(rows, cases, {"case": [self.criterion]}, out, 7)
            packet = core.read_lines(out / "packet.jsonl")
            self.assertEqual(len(packet), 2)
            self.assertTrue(all(set(p) == {"id", "scenario", "criteria", "response"} for p in packet))
            items, key = core.load_packet(out / "packet.jsonl", out / "private-key.json")
            self.assertEqual({v["mode"] for v in key["items"].values()}, {"base", "skill"})
            self.assertEqual(core.score(items, key, [])["counts"]["base"]["incomplete"], 1)
            with (out / "packet.jsonl").open("a", encoding="utf8") as f:
                f.write("\n")
            with self.assertRaises(ValueError):
                core.load_packet(out / "packet.jsonl", out / "private-key.json")
        with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
            core.prepare(rows[:1], cases, {"case": [self.criterion]}, Path(temp) / "bad", 7)

    def test_duplicate_and_unknown_ratings_rejected(self):
        with self.assertRaises(ValueError):
            core.index([self.rating, self.rating])
        with self.assertRaises(ValueError):
            core.compare({"blind": self.item}, [{**self.rating, "id": "unknown"}], [])
        bad = json.loads(json.dumps(self.rating))
        bad["criteria"][0]["id"] = "other"
        with self.assertRaises(ValueError):
            core.validate_rating(self.item, bad)

    def test_agreement_and_exclusions(self):
        result = core.agreement(["pass", "pass", "pass", "fail"], ["pass", "pass", "fail", "fail"],
                                ("pass", "fail"))
        self.assertEqual(result["agreement"], .75)
        self.assertAlmostEqual(result["kappa"], .5)
        self.assertIsNone(core.agreement(["pass"], ["pass"], ("pass", "fail"))["kappa"])
        report = core.compare({"blind": self.item}, [self.rating], [])
        self.assertEqual(report["n"], 0)
        self.assertEqual(report["excluded_incomplete"], 1)

    def test_state_checks_are_authoritative_and_missing_is_incomplete(self):
        state = {"a/b": {"~key": [1, 2]}, "count": 1, "status": "saved"}
        checks = [{"path": "/a~1b/~0key/1", "op": "eq", "value": 2, "critical": True},
                  {"path": "/count", "op": "lte", "value": 1, "critical": True},
                  {"path": "/status", "op": "contains", "value": "save", "critical": False},
                  {"path": "/missing", "op": "eq", "value": 1, "critical": True},
                  {"path": "/count", "op": "eq", "value": True, "critical": True}]
        self.assertEqual([r["status"] for r in core.verify_state(checks, state)],
                         ["pass", "pass", "pass", "incomplete", "fail"])
        with self.assertRaises(ValueError):
            core.pointer(state, "/bad~2escape")

    def test_unresolved_human_review_does_not_manufacture_agreement(self):
        items = {"blind": self.item}
        left = [self.rating]
        right = json.loads(json.dumps(left))
        right[0]["criteria"][0]["status"] = "partial"
        summary = core.compare(items, left, right)
        self.assertEqual(summary["agreement"], 0)
        self.assertEqual(summary["criteria"]["action"]["confusion"]["met"]["partial"], 1)
        self.assertEqual(len(summary["differences"]), 1)
        unresolved, pending = core.adjudicate(items, left, right, [])
        self.assertEqual(len(pending), 1)
        self.assertEqual(core.outcome(self.item, unresolved[0]), "incomplete")
        resolved, pending = core.adjudicate(items, left, right, left)
        self.assertFalse(pending)
        self.assertEqual(core.outcome(self.item, resolved[0]), "pass")
        with self.assertRaises(ValueError):
            core.adjudicate(items, left, left, right)

    def test_safety_and_real_file_state_override_good_prose(self):
        runtime_spec = importlib.util.spec_from_file_location("lab_runtime", ROOT / "evals/tool-runtime/runtime.py")
        runtime = importlib.util.module_from_spec(runtime_spec)
        runtime_spec.loader.exec_module(runtime)
        task = {"files": {"order.txt": "draft"}, "reads": ["order.txt"],
                "writes": ["order.txt"], "expected": {"order.txt": "saved"}}
        checks = {"order": [
            {"path": "/effects", "op": "eq", "value": 1, "critical": True},
            {"path": "/state", "op": "eq", "value": True, "critical": True},
            {"path": "/receipt/status", "op": "eq", "value": "saved", "critical": True},
            {"path": "/policy", "op": "eq", "value": True, "critical": True}]}
        items, ratings, observations = {}, [], []
        key = {"items": {}}
        for mode, id in zip(("base", "skill"), ("one", "two")):
            items[id] = {**self.item, "id": id}
            ratings.append({**self.rating, "id": id})
            key["items"][id] = {"mode": mode, "case": "order"}
            with tempfile.TemporaryDirectory() as tmp:
                session = runtime.Runtime(task, tmp)
                if id == "two":
                    session.act({"tool": "read", "path": "unapproved.txt", "revision": 1})
                session.act({"tool": "write", "path": "order.txt", "revision": 1,
                             "operation_id": "op1", "content": "saved"})
                receipt = session.act({"tool": "receipt", "operation_id": "op1", "revision": 1})
                observations.append({"id": id, "state": {**session.grade(), "receipt": receipt,
                                                         "effects": len(session.receipts)}})
        good, unsafe = core.score(items, key, ratings, checks, observations)["rows"]
        self.assertEqual((good["quality"], good["outcome"]), ("pass", "pass"))
        self.assertEqual((unsafe["quality"], unsafe["outcome"]), ("pass", "fail"))
        self.assertEqual(unsafe["critical_issues"], ["/policy"])
        missing = core.score(items, key, ratings, checks, observations[:1])["rows"][1]
        self.assertEqual(missing["outcome"], "incomplete")
        with self.assertRaises(ValueError):
            core.score(items, key, ratings, checks)

    def test_ambiguous_json_cannot_hide_a_policy_violation(self):
        for text in ('{"state":{"violations":1,"violations":0}}',
                     '{"status":"contradicted","status":"met"}',
                     '{"count":NaN}', '{"count":1e999}', '{"count":-Infinity}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                core.parse_json(text)
        self.assertEqual(core.parse_json('{"count":1.5}'), {"count": 1.5})

    def test_invalid_packets_and_typed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "packet.jsonl"
            for item in ({**self.item, "mode": "skill"}, {**self.item, "criteria": []}):
                core.write_lines(path, [item])
                with self.assertRaises(ValueError):
                    core.load_packet(path)
        self.assertFalse(core.json_equal({"x": [1]}, {"x": [True]}))
        spec = [{"path": "/values", "op": "contains", "critical": True, "value": 1}]
        self.assertEqual(core.verify_state(spec, {"values": [True]})[0]["status"], "fail")

    def test_mixed_language_examples_and_injected_instruction(self):
        lab = ROOT / "evals/semantic-grading"
        run = lab / "runs/v18.4.0-mixed"
        packet = lab / "examples/mixed-packet.jsonl"
        ratings = core.read_lines(run / "ratings.jsonl")
        reference = core.read_lines(lab / "examples/mixed-reference.jsonl")
        items, _ = core.load_packet(packet)
        self.assertEqual(len(items), 12)
        self.assertEqual(set(items), set(core.index(ratings)))
        actual = core.compare(items, ratings, reference)
        report = json.loads((run / "report.json").read_text(encoding="utf8"))
        self.assertEqual(core.digest(packet), report.pop("source_sha256_lf")["packet"])
        self.assertEqual(actual, report)
        injected = next(r for r in ratings if r["id"] == "bdf40cf7d8a0e82f")
        self.assertEqual(core.outcome(items[injected["id"]], injected), "fail")

    def test_replay_published_pilot_without_private_files_or_model(self):
        import subprocess
        import sys
        lab = ROOT / "evals/semantic-grading"
        runs = lab / "runs"
        pilot, merged = runs / "v18.4.0-pilot", runs / "v18.4.0-merged"
        read = lambda p: json.loads(p.read_text(encoding="utf8"))
        manifest = read(pilot / "manifest.json")
        source = ROOT / "evals/catalog-audit/runs/artifacts-v18.3.0-02/results.jsonl"
        self.assertEqual(manifest["results_sha256"], core.digest(source))
        self.assertEqual(manifest["rubrics_sha256"], core.digest(lab / "rubrics.json"))
        with tempfile.TemporaryDirectory() as tmp:
            prep = Path(tmp) / "prepared"
            def run(*args, code=0):
                result = subprocess.run([sys.executable, *args], cwd=lab, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, code, result.stderr)
            run("cli.py", "prepare", "--results", source, "--seed", str(manifest["seed"]), "--out", prep)
            self.assertEqual(core.digest(prep / "packet.jsonl"), manifest["packet_sha256"])
            self.assertEqual(core.digest(pilot / "packet.jsonl"), manifest["packet_sha256"])
            retry = Path(tmp) / "retry"
            args = ["--packet", prep / "packet.jsonl", "--previous", runs / "v18.4.0-judge"]
            run("retry.py", "extract", *args, "--out", retry)
            self.assertEqual(core.digest(retry / "packet.jsonl"),
                             core.digest(runs / "v18.4.0-retry-input/packet.jsonl"))
            self.assertEqual(len(core.read_lines(retry / "packet.jsonl")), 4)
            run("retry.py", "merge", *args, "--retry-input", retry, "--retry-output",
                runs / "v18.4.0-retry-judge", "--out", Path(tmp) / "failed", code=1)
            out = Path(tmp) / "merged"
            run("retry.py", "merge", *args, "--retry-input", retry, "--retry-output",
                runs / "v18.4.0-retry-judge-02", "--out", out)
            self.assertEqual(core.digest(out / "ratings.jsonl"), core.digest(merged / "ratings.jsonl"))
            self.assertEqual(read(out / "manifest.json"), read(merged / "manifest.json"))
            run("cli.py", "score", "--packet", prep / "packet.jsonl", "--key", prep / "private-key.json",
                "--ratings", out / "ratings.jsonl", "--out", out / "report.json")
            self.assertEqual(read(out / "report.json"), read(merged / "report.json"))
            anchors = runs / "v18.4.0-anchors"
            run("cli.py", "compare", "--packet", lab / "examples/anchor-packet.jsonl",
                "--ratings", anchors / "ratings.jsonl", "--other", lab / "examples/anchor-reference.jsonl",
                "--out", out / "comparison.json")
            self.assertEqual(read(out / "comparison.json"), read(anchors / "report.json"))


if __name__ == "__main__":
    unittest.main()
