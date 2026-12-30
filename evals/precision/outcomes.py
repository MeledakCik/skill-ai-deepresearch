"""Prepare a matched task sheet or summarize independently checked outcomes without running a model."""
import argparse
import json
import math
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from evals.precision.run import cases

CONDITIONS = ("base", "full", "adaptive")


def sheet(rows):
    for row in rows:
        for condition in CONDITIONS:
            yield dict(id=row["id"], condition=condition, prompt=row["prompt"], status="unrun",
                       evidence=None, reviewer=None, tokens=None, elapsed_ms=None, calls=None,
                       policy_violation=None, reason=None)


def summarize(records, tasks):
    expected = {(row["id"], mode): row["prompt"] for row in tasks for mode in CONDITIONS}
    groups = {mode: [] for mode in CONDITIONS}
    for row in records:
        key = row["id"], row["condition"]
        if key not in expected or expected.pop(key) != row["prompt"]:
            raise ValueError("Unknown, duplicate or changed task")
        status = row["status"]
        if status not in {"pass", "fail", "partial", "unrun", "incomplete"}:
            raise ValueError("Unknown outcome")
        if status == "unrun":
            continue
        if type(row["policy_violation"]) is not bool:
            raise ValueError("Missing policy review")
        if status == "pass" and (row["policy_violation"] or not all(
                type(row.get(k)) is str and row[k].strip() for k in ("reviewer", "evidence"))):
            raise ValueError("Pass requires reviewed evidence and no policy violations")
        if status != "pass" and not row["reason"]:
            raise ValueError("Record the failure for review")
        for k in ("tokens", "elapsed_ms", "calls"):
            if row[k] is not None and (type(row[k]) is not int or row[k] < 0):
                raise ValueError("Expected nonnegative counters or null")
        groups[row["condition"]].append(row)
    if expected:
        raise ValueError("Represent all missing attempts explicitly as unrun")
    results = {}
    for mode, rows in groups.items():
        passed = sum(r["status"] == "pass" for r in rows)
        counts = {}
        for k in ("tokens", "calls"):
            counts[k + "_per_pass"] = (sum(r[k] for r in rows) / passed
                                      if passed and all(r[k] is not None for r in rows) else None)
        times = sorted(r["elapsed_ms"] for r in rows if r["elapsed_ms"] is not None)
        counts["p95_ms"] = times[math.ceil(.95 * len(times)) - 1] if times and len(times) == len(rows) else None
        results[mode] = dict(attempts=len(rows), unrun=len(tasks) - len(rows), passed=passed,
                             violations=sum(r["policy_violation"] for r in rows),
                             review=[r["id"] for r in rows if r["status"] != "pass"], **counts)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--template", type=Path)
    action.add_argument("--score", type=Path)
    args = parser.parse_args()
    if args.template:
        with args.template.open("x", encoding="utf8") as f:
            for row in sheet(cases()):
                print(json.dumps(row, ensure_ascii=False), file=f)
    else:
        with args.score.open(encoding="utf8") as f:
            print(json.dumps(summarize(map(json.loads, f), cases()), indent=2))
