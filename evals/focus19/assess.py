"""Replay frozen numerical prompts, skill-specific route fixtures and paired SQL queries."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.focus19 import collect
from evals.field19 import score, queries, run
from scripts import sync, number_check, tool_policy, task_plan

load = lambda path: json.loads(path.read_bytes(), object_pairs_hook=number_check.unique)


def route_checks():
    cases = load(HERE / "decisions.json")
    score.require(cases.keys() == sync.SKILLS.keys() == tool_policy.OWNERS.keys())
    sample = load(HERE / "example.json")
    results = {}
    for skill, (goal, capability) in cases.items():
        route = sample["routes"][0]
        available = dict(route, name="evidence", capability=capability, cost_units=1)
        wrong = dict(route, name="unrelated", capability="web" if capability != "source" else "screen")
        task = dict(sample, skill=skill, task=goal, routes=[wrong, available])
        del task["measurement"]
        chosen = task_plan.plan(task)
        score.require(chosen.get("route") == "evidence")
        checks = 1
        for patch in [dict(allowed=False), dict(verifiable=False), dict(scope="other"), dict(revision="r0"),
                      dict(tokens=2000), dict(effect="write")]:
            bad = dict(task, routes=[wrong, dict(available, **patch)])
            score.require(task_plan.plan(bad)["next"] == "checkpoint")
            checks += 1
        scalar = dict(sample, skill=skill, routes=[wrong, route])
        score.require(number_check.execute(scalar)["status"] == "matched")
        score.require(number_check.execute(dict(scalar, measurement=dict(sample["measurement"], value="41.10")))["status"] == "reject")
        checks += 2
        tabular = dict(task, task="Hitung rata-rata tabel", measurement=dict(metric="mean", unit="ms",
                       records=[0, 2, "2.5"], value="1.5"), routes=[wrong, dict(available, capability="sqlite")])
        plan = task_plan.plan(tabular)
        score.require(plan["capability"] == "sqlite" and plan["instructions"] == tool_policy.focus(skill, "aggregate", "sqlite"))
        answer = number_check.execute(tabular)
        score.require(answer["capability"] == "sqlite" and answer["status"] == "matched")
        score.require(number_check.execute(dict(tabular, denied=True))["status"] == "stop_denied")
        checks += 2
        results[skill] = dict(capability=capability, checks=checks)
    return results


def report():
    checks = route_checks()
    rows = []
    for name in collect.MODELS:
        old = run.HERE / "runs" / name
        previous = score.evaluate(old, run.HERE / "retries" / name)
        current = score.evaluate(HERE / "direct" / name, HERE / "retries" / name, build_prompt=collect.draft)
        current["previous_guide"] = previous["guide"]["correct"]
        sql = queries.evaluate(HERE / "sql" / name, model=name, build_prompt=collect.sql)
        current["sql"] = sql
        rows.append(current)
    short = sum(len(collect.draft(g, [], True)) - len(collect.draft(g, [], False))
                for g, sample, guide in run.batches() if guide)
    long = sum(len(run.GUIDES[g["skill"]]) for g, sample, guide in run.batches() if guide)
    return dict(version="19.1.0", cases_sha256=run.LOCK, cases=108, batch_size=9, queries_per_mode=6,
                checks=sum(r["checks"] for r in checks.values()), skills=checks, runs=rows,
                guide_chars=dict(full=long, focused=short))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    p.add_argument("--routes", action="store_true")
    args = p.parse_args()
    if args.routes:
        print(len(route_checks()), "skill paths checked")
    else:
        result = report()
        path = HERE / "report.json"
        if args.write:
            path.write_bytes((json.dumps(result, indent=2) + "\n").encode())
        score.require(result == load(path))
        print(result["checks"], result["guide_chars"])
        for row in result["runs"]:
            print(row["model"], [v[k]["correct"] for v in (row, row["sql"]) for k in ("base", "guide")])
