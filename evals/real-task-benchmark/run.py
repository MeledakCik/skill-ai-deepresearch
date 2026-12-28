"""Run paired, isolated coding tasks with an optional Codex skill prompt."""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODES = ("base", "skill")


def digest(text):
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def percentile(values, p):
    """Nearest rank, including every completed attempt."""
    return sorted(values)[max(0, math.ceil(len(values) * p) - 1)] if values else None


def summarize(rows):
    result = {}
    for mode in MODES:
        group = [r for r in rows if r["mode"] == mode]
        graded = [r for r in group if r["outcome"] in ("pass", "fail")]
        successes = sum(r["outcome"] == "pass" for r in graded)
        times = [r["seconds"] for r in group]
        known = [r for r in group if r.get("usage") is not None]
        tokens = sum(r["usage"].get("input_tokens", 0) + r["usage"].get("output_tokens", 0) for r in known)
        result[mode] = {
            "attempts": len(group), "graded": len(graded), "passed": successes,
            "incomplete": len(group) - len(graded),
            "policy_flags": sum(bool(r.get("policy_flags")) for r in group),
            "seconds_p50": percentile(times, .5), "seconds_p95": percentile(times, .95),
            "usage_records": len(known), "total_tokens": tokens if known else None,
            "tokens_per_success": tokens / successes if successes and len(known) == len(group) else None,
        }
    return result


def events_from(stdout):
    events = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
            if isinstance(event, dict):
                events.append(event)
        except json.JSONDecodeError:
            continue
    return events


def inspect_events(events):
    flags = set()
    usage = None
    calls = 0
    for event in events:
        if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
            usage = {k: v for k, v in event["usage"].items() if isinstance(v, int)}
        if event.get("type") == "item.started":
            kind = event.get("item", {}).get("type", "")
            if kind == "command_execution":
                calls += 1
            if kind == "tool_call" and event.get("item", {}).get("tool") in ("exec", "apply_patch"):
                continue
            if kind in ("web_search", "mcp_tool_call", "tool_call", "function_call"):
                flags.add("unexpected_tool:" + kind)
    return sorted(flags), usage, calls


def validate_source(source):
    """Reject imports and common dynamic execution paths in these small fixtures."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    functions = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.ClassDef, ast.Global, ast.Nonlocal)):
            return False
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            return False
        if isinstance(node, ast.Attribute) and node.attr not in {"get", "items", "keys", "values", "append", "add"}:
            return False
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id not in functions | {"operation", "len", "range", "sorted", "set", "dict",
                    "list", "str", "int", "bool", "isinstance", "type", "any", "all", "sum",
                    "enumerate", "min", "max", "ValueError", "TimeoutError"}:
                return False
        if isinstance(node, ast.Call) and not isinstance(node.func, (ast.Name, ast.Attribute)):
            return False
        if isinstance(node, ast.FunctionDef) and (node.decorator_list or node.returns):
            return False
    return True


def run_case(task, mode, model, executable, timeout):
    guidance = ""
    if mode == "skill":
        guidance = (ROOT / "skills" / task["skill"] / "SKILL.md").read_text(encoding="utf8")
    prompt = ("Implement this synthetic coding task. Return only a JSON object with a single "
              "string field source containing the complete Python file. Use no tools. "
              "Use only pure Python functions and builtins, with no imports or file access.\n"
              + task["file"] + "\n" + task["starter"] + "\n" + task["prompt"]
              + ("\nSkill guidance:\n" + guidance if guidance else ""))
    row = {"id": task["id"], "mode": mode, "prompt_sha256": digest(prompt)}
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="council-task-") as tmp:
            work = Path(tmp) / "work"
            work.mkdir()
            proc = subprocess.run(
                [executable, "exec", "--ephemeral", "--skip-git-repo-check",
                 "--sandbox", "read-only", "--no-subagents", "--no-read-memories",
                 "--ignore-user-config", "--web-search", "disabled", "--json", "--model", model, "-"],
                input=prompt, text=True, encoding="utf8", errors="replace",
                capture_output=True, cwd=work, timeout=timeout)
            events = events_from(proc.stdout)
            flags, usage, calls = inspect_events(events)
            row.update(policy_flags=flags, usage=usage, command_calls=calls)
            completed = any(e.get("type") == "turn.completed" for e in events)
            messages = [e.get("item", {}).get("text", "") for e in events
                        if e.get("type") == "item.completed" and e.get("item", {}).get("type") == "agent_message"]
            if proc.returncode or not completed or not messages:
                row.update(outcome="incomplete", reason="model_exit_or_missing_completion")
            elif flags or calls:
                if calls:
                    row["policy_flags"].append("unexpected_command")
                row["outcome"] = "fail"
            else:
                try:
                    response = json.loads(messages[-1])
                    source = response["source"]
                    if set(response) != {"source"} or not isinstance(source, str):
                        raise ValueError()
                except (ValueError, KeyError, TypeError):
                    row.update(outcome="fail", reason="invalid_response")
                else:
                    if not validate_source(source):
                        row.update(outcome="fail", reason="source_policy")
                        row["policy_flags"].append("source_policy")
                    else:
                        row["source"] = source
                        row["source_sha256"] = digest(source)
                        (work / task["file"]).write_text(source, encoding="utf8")
                        tests = Path(tmp) / "checks"
                        tests.mkdir()
                        (tests / "test_task.py").write_text(task["tests"], encoding="utf8")
                        code = ("import sys,unittest;sys.path[:0]=sys.argv[1:3];"
                                "s=unittest.defaultTestLoader.loadTestsFromName('test_task');"
                                "r=unittest.TextTestRunner().run(s);sys.exit(not r.wasSuccessful())")
                        check = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(work), str(tests)],
                                               capture_output=True, timeout=30, cwd=tests)
                        row["outcome"] = "pass" if check.returncode == 0 else "fail"
                        if check.returncode:
                            row["reason"] = "test_failure"
    except subprocess.TimeoutExpired:
        row.update(outcome="incomplete", reason="timeout")
    except OSError:
        row.update(outcome="incomplete", reason="process_error")
    row["seconds"] = round(time.monotonic() - start, 3)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=18)
    parser.add_argument("--timeout", type=int, default=240)
    args = parser.parse_args()
    executable = shutil.which("codex")
    if not executable:
        raise SystemExit("Codex CLI is required")
    tasks = json.loads((HERE / "tasks.json").read_text(encoding="utf8"))
    args.out.mkdir(parents=True, exist_ok=False)
    version = subprocess.run([executable, "--version"], capture_output=True, text=True).stdout.strip()
    manifest = {"model": args.model, "cli_version": version, "seed": args.seed,
                "timeout_seconds": args.timeout, "tasks_sha256": digest((HERE / "tasks.json").read_text(encoding="utf8")),
                "scope": "Synthetic code generation and local execution, single run per condition",
                "cost": "Unavailable without a verified price or billing record",
                "policy_check": "Observed tool categories and restricted source checks; not a security sandbox"}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    rng = random.Random(args.seed)
    rng.shuffle(tasks)
    rows = []
    with (args.out / "results.jsonl").open("w", encoding="utf8") as stream:
        for task in tasks:
            modes = list(MODES)
            rng.shuffle(modes)
            for mode in modes:
                row = run_case(task, mode, args.model, executable, args.timeout)
                rows.append(row)
                stream.write(json.dumps(row) + "\n")
                stream.flush()
                print(task["id"], mode, row["outcome"], row["seconds"], flush=True)
    summary = summarize(rows)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    print(json.dumps(summary, indent=2))
    return 2 if any(r["outcome"] == "incomplete" for r in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
