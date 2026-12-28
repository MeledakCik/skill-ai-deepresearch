"""Evaluate minimal multi-skill selection with a no-tools Codex router."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from scripts.sync import SKILLS


def read(name):
    return [json.loads(line) for line in (HERE / name).read_text(encoding="utf8").splitlines() if line]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repetitions", type=int, default=2)
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("repetitions must be positive")
    codex = shutil.which("codex")
    if not codex:
        raise SystemExit("Codex CLI required")
    prompts = read("prompts.jsonl")
    labels = {r["id"]: set(r["skills"]) for r in read("labels.jsonl")}
    if len(prompts) != len(labels) or {p["id"] for p in prompts} != set(labels):
        raise SystemExit("Invalid labels")
    if any(not value <= set(SKILLS) for value in labels.values()):
        raise SystemExit("Unknown skill")
    catalog = {name: spec["description"] for name, spec in SKILLS.items()}
    args.out.mkdir(parents=True, exist_ok=False)
    rows, calls = [], []
    for repetition in range(args.repetitions):
        order = prompts.copy()
        random.Random(1802 + repetition).shuffle(order)
        for offset in range(0, len(order), 12):
            batch = order[offset:offset + 12]
            prompt = ("Select the minimum set of skills needed for each request. Include multiple "
                      "skills only for distinct requested outcomes. Use [] if none. Use no tools. "
                      'Return JSON {"routes":[{"id":"...","skills":["..."]}]}.\\n'
                      + json.dumps({"catalog": catalog, "cases": batch}, ensure_ascii=False))
            start = time.monotonic()
            predictions, usage = {}, None
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    proc = subprocess.run([codex, "exec", "--ephemeral", "--skip-git-repo-check",
                        "--sandbox", "read-only", "--no-subagents", "--no-read-memories",
                        "--ignore-user-config", "--web-search", "disabled", "--json", "--model", args.model, "-"],
                        input=prompt, capture_output=True, text=True, encoding="utf8", cwd=tmp, timeout=240)
                events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
                if proc.returncode or any(e.get("type") == "item.started" for e in events):
                    raise ValueError("tool_or_process_error")
                messages = [e["item"]["text"] for e in events if e.get("type") == "item.completed"
                            and e.get("item", {}).get("type") == "agent_message"]
                usage = next((e.get("usage") for e in events if e.get("type") == "turn.completed"), None)
                routes = json.loads(messages[-1])["routes"]
                predictions = {r["id"]: r["skills"] for r in routes}
                if len(routes) != len(batch) or set(predictions) != {p["id"] for p in batch}:
                    raise ValueError("invalid_ids")
                if any(not isinstance(v, list) or len(v) != len(set(v)) or not set(v) <= set(SKILLS)
                       for v in predictions.values()):
                    raise ValueError("invalid_skills")
            except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.TimeoutExpired):
                predictions = {}
            calls.append({"repetition": repetition + 1, "usage": usage,
                          "seconds": round(time.monotonic() - start, 3)})
            for case in batch:
                predicted = set(predictions[case["id"]]) if case["id"] in predictions else None
                expected = labels[case["id"]]
                rows.append({"id": case["id"], "repetition": repetition + 1,
                    "predicted": sorted(predicted) if predicted is not None else None,
                    "exact": predicted == expected if predicted is not None else None,
                    "extra": sorted(predicted - expected) if predicted is not None else None,
                    "missing": sorted(expected - predicted) if predicted is not None else None})
    graded = [r for r in rows if r["exact"] is not None]
    tp = sum(len(labels[r["id"]] & set(r["predicted"])) for r in graded)
    fp = sum(len(r["extra"]) for r in graded)
    fn = sum(len(r["missing"]) for r in graded)
    summary = {"model": args.model, "unique_cases": len(prompts), "repetitions": args.repetitions,
               "graded": len(graded), "incomplete": len(rows) - len(graded),
               "exact": sum(r["exact"] is True for r in graded),
               "micro_precision": tp / (tp + fp) if tp + fp else None,
               "micro_recall": tp / (tp + fn) if tp + fn else None,
               "extra_selections": fp, "missing_selections": fn,
               "usage_records": sum(c["usage"] is not None for c in calls)}
    for name, data in (("results.jsonl", rows), ("calls.jsonl", calls)):
        (args.out / name).write_text("".join(json.dumps(r) + "\n" for r in data), encoding="utf8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    print(json.dumps(summary, indent=2))
    return 2 if summary["incomplete"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
