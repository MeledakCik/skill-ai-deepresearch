"""Aggregate opt-in measurements from a trusted host. Never collect prompts or contact a service."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import router, task_plan, verify_result


def require(ok):
    if not ok:
        raise ValueError("Invalid measurement")


def measurement(row, step=False):
    fields = {"tokens", "elapsed_ms", "cost_microusd", "result"}
    if step:
        fields.update({"skill", "tool_failures", "references"})
        require(row["skill"] in router.CONTRACTS)
        require(type(row["references"]) is list)
        root = Path(__file__).resolve().parents[1] / "skills" / row["skill"]
        known = {path.name for path in (root / "references").glob("*.md")}
        require(set(row["references"]) <= known)
    require(row.keys() == fields and row["result"] in {"pass", "reject", "unverified"})
    for key in fields - {"result", "skill", "references"}:
        task_plan.units(row[key])


def summarize(lines):
    stats = {name: Counter() for name in router.CONTRACTS}
    tasks = correct = 0
    for line in lines:
        data = json.loads(line, object_pairs_hook=verify_result.unique)
        require(data.keys() in ({"expected", "steps"}, {"expected", "steps", "baseline"}))
        expected, steps = data["expected"], data["steps"]
        require(type(expected) is list and type(steps) is list)
        require(set(expected) <= stats.keys() and len(set(expected)) == len(expected))
        for item in steps:
            measurement(item, step=True)
            row = stats[item["skill"]]
            row["calls"] += 1
            row[item["result"]] += 1
            for key in ("tokens", "elapsed_ms", "cost_microusd", "tool_failures"):
                row[key] += item[key]
            row["references"] += len(item["references"])
        selected = {s["skill"] for s in steps}
        tasks += 1
        correct += selected == set(expected)
        for name in selected | set(expected):
            stats[name]["missed"] += name not in selected
            stats[name]["extra"] += name not in expected
        if "baseline" in data:
            base = data["baseline"]
            measurement(base)
            # Multi-step results cannot isolate a single skill's contribution.
            require(len(steps) == 1 and selected == set(expected))
            item = steps[0]
            require("unverified" not in (item["result"], base["result"]))
            row = stats[item["skill"]]
            row["pairs"] += 1
            row["net_passes"] += (item["result"] == "pass") - (base["result"] == "pass")
            for key in ("tokens", "elapsed_ms", "cost_microusd"):
                row["delta_" + key] += item[key] - base[key]
    require(tasks > 0)
    return tasks, correct, stats


def percent(n, d):
    return f"{n / d:.1%}" if d else "n/a"


def report(tasks, correct, stats):
    yield "# Local skill performance"
    yield f"\nExact selection on {correct}/{tasks} tasks ({percent(correct, tasks)})."
    yield "Rates use verified calls only. Paired changes use skill minus baseline. Costs in micro-USD."
    yield "\n|Skill|Calls|Pass|Reject|Unverified|Pass rate|Reject rate|Missed|Extra|Tool errors|Refs|Tokens|ms|Cost|"
    yield "|---|" + "---:|" * 13
    for name, row in sorted(stats.items(), key=lambda pair: (-pair[1]["calls"], pair[0])):
        n = row["pass"] + row["reject"]
        fields = [name, row["calls"], row["pass"], row["reject"], row["unverified"],
                  percent(row["pass"], n), percent(row["reject"], n), row["missed"], row["extra"],
                  row["tool_failures"], row["references"], row["tokens"], row["elapsed_ms"], row["cost_microusd"]]
        yield "|" + "|".join(map(str, fields)) + "|"
    yield "\n## Matched single-skill comparisons\n"
    if not any(row["pairs"] for row in stats.values()):
        yield "No comparable pairs."
        return
    yield "|Skill|Pairs|Pass change (pp)|Token change|Time change (ms)|Cost change|"
    yield "|---|---:|---:|---:|---:|---:|"
    for name, row in sorted(stats.items()):
        if row["pairs"]:
            change = 100 * row["net_passes"] / row["pairs"]
            yield (f"|{name}|{row['pairs']}|{change:+.1f}|{row['delta_tokens']:+d}|"
                   f"{row['delta_elapsed_ms']:+d}|{row['delta_cost_microusd']:+d}|")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements", type=Path)
    args = parser.parse_args()
    try:
        with args.measurements.open(encoding="utf-8-sig") as stream:
            print("\n".join(report(*summarize(stream))))
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        sys.exit("Invalid measurements. See evals/release19/README.md for the JSONL schema.")
