"""Collect v19.1 matched runs with the frozen field inputs. Separate from historical records."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.field19 import queries, run
from scripts import task_plan, tool_policy

MODELS = ("gpt-5.6-luna", "gpt-6-luna")


def draft(group, sample, guided):
    return run.prompt(group, sample, guided, override=tool_policy.focus(group["skill"], "aggregate", "draft"))


def sql(group, guided):
    route = task_plan.EXAMPLE["routes"][0]
    decision = task_plan.plan(dict(
        task_plan.EXAMPLE, skill=group["skill"], task="Calculate values from rows",
        routes=[dict(route, name="local-query", capability="sqlite"),
                dict(route, name="unrelated", capability="screen", cost_units=0)]))
    if decision.get("route") != "local-query" or decision["next"] != "confirm_current_state":
        raise ValueError("Expected a permitted, read-only SQLite plan")
    return queries.ask(group, guided, override=decision["instructions"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("model", choices=MODELS)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--only", choices=("direct", "sql"))
    args = p.parse_args()
    if args.only != "sql":
        run.run(args.model, args.out / "direct" / args.model, build_prompt=draft)
    if args.only != "direct":
        print(queries.evaluate(args.out / "sql" / args.model, True, model=args.model, build_prompt=sql))
