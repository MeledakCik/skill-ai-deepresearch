"""Check saved evidence and recompute exact, paired results without calling a model."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.field19 import run


def expected(topic, rows):
    if topic == "ci":
        return [sum(t for _, outcome, t in rows if outcome != "skipped"),
                max((t for _, outcome, t in rows if outcome == "success"), default=0),
                sum(outcome == "failure" for _, outcome, t in rows)]
    if topic == "diff":
        return [sum(a+b for a, b in rows), sum(a-b for a, b in rows), sum(a < b for a, b in rows)]
    if topic == "deps":
        counts = Counter(dep for names in rows.values() for dep in set(names))
        return [len(rows), len(counts.keys() - rows.keys()), sum(n >= 2 for n in counts.values())]
    if topic == "zip":
        sizes = [(a, b) for name, a, b in rows if name != "LICENSE"]
        return [sum(a for a, b in sizes), sum(a-b for a, b in sizes), sum(2*b < a for a, b in sizes)]
    if topic == "budget":
        cost = {name: (n+2)//3 for name, n in rows}
        core = cost.pop("SKILL.md")
        return [core, core + sum(cost.values()), core + max(cost.values(), default=0)]
    if topic == "pairs":
        return [sum(a == 1 != b for a, b in rows), sum(a != 1 == b for a, b in rows),
                sum(a == b == 0 for a, b in rows)]
    raise ValueError(topic)


def mark(topic, sample, answers):
    """Blind, deterministic check. This function never receives model or condition."""
    return {x["id"]: answers.get(x["id"]) == expected(topic, x["data"]) for x in sample}


def require(ok):
    if not ok:
        raise ValueError("Invalid field benchmark evidence")


def evaluate(folder, retries=None, *, build_prompt=run.prompt):
    modes = {"base": {}, "guide": {}}
    totals = {}
    paths = set()
    versions = set()
    for g, sample, guide in run.batches():
        mode = "guide" if guide else "base"
        path = folder / (sample[0]["id"] + "-" + mode + ".json")
        paths.add(path.name)
        data = json.loads(path.read_bytes(), object_pairs_hook=run.unique)
        retried = 0
        if data["status"] == "incomplete" and retries and (retries / path.name).exists():
            retry = json.loads((retries / path.name).read_bytes(), object_pairs_hook=run.unique)
            require(all(data[k] == retry[k] for k in ["model", "cli", "cases_sha256", "prompt_sha256"]))
            require(not data["answers"] and data["usage"] is None and data["elapsed_ms"] > 0)
            retry["elapsed_ms"] += data["elapsed_ms"]
            data = retry
            retried = 1
        require(data["model"] == folder.name and data["cases_sha256"] == run.LOCK and
                data["prompt_sha256"] == run.digest(build_prompt(g, sample, guide)))
        versions.add(data["cli"])
        items, status = data["answers"], data["status"]
        require(status in ("ok", "policy", "invalid", "incomplete"))
        require(set(items) == ({x["id"] for x in sample} if status == "ok" else set()))
        require(all(type(v) is list and len(v) == 3 and all(type(n) is int for n in v) for v in items.values()))
        require(type(data["elapsed_ms"]) is int and data["elapsed_ms"] > 0)
        result = mark(g["topic"], sample, items)
        require(not result.keys() & modes[mode].keys())
        modes[mode].update(result)
        t = totals.setdefault(mode, dict(correct=0, attempts=0, ungraded=0, invalid=0, policy=0, batches=0,
                                         elapsed_ms=0, times=[], tokens=0, usage_records=0, retries=0, by_topic={}))
        t["retries"] += retried
        t["attempts"] += len(sample)
        t["batches"] += 1
        t["correct"] += sum(result.values())
        t["by_topic"].setdefault(g["topic"], 0)
        t["by_topic"][g["topic"]] += sum(result.values())
        if status != "ok":
            t["ungraded" if status == "incomplete" else status] += len(sample)
        t["elapsed_ms"] += data["elapsed_ms"]
        t["times"].append(data["elapsed_ms"])
        if data["usage"] is not None:
            usage = data["usage"]
            require(all(type(usage[k]) is int and usage[k] >= 0 for k in ["input_tokens", "output_tokens"]))
            t["tokens"] += usage["input_tokens"] + usage["output_tokens"]
            t["usage_records"] += 1
    require(paths == {p.name for p in folder.glob("*.json")} and len(versions) == 1)
    for t in totals.values():
        t["median_batch_ms"] = median(t.pop("times"))
        if t["usage_records"] != t["batches"]:
            t["tokens"] = None
        t["tokens_per_correct"] = round(t["tokens"] / t["correct"]) if t["tokens"] and t["correct"] and not t["retries"] else None
    a, b = modes.values()
    require(a.keys() == b.keys() and len(a) == 108)
    paired = None
    if not any(t["ungraded"] for t in totals.values()):
        paired = dict(gains=sum(b[k] and not a[k] for k in a), losses=sum(a[k] and not b[k] for k in a),
                      both=sum(a[k] and b[k] for k in a), neither=sum(not (a[k] or b[k]) for k in a))
    return dict(model=folder.name, cli=versions.pop(), **totals, paired=paired, billed_cost=None)


def summary():
    from evals.field19 import queries
    runs = [evaluate(d, HERE / "retries" / d.name) for d in sorted((HERE / "runs").iterdir()) if d.is_dir()]
    require(len(runs) >= 2)
    return {"cases_sha256": run.LOCK, "cases": 108, "batch_size": 9, "runs": runs,
            "sql_model": queries.MODEL, "sql": queries.evaluate(HERE / "sql")}


if __name__ == "__main__":
    result = summary()
    path = HERE / "report.json"
    if sys.argv[1:] == ["--write"]:
        path.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    require(json.loads(path.read_bytes()) == result)
    for row in result["runs"]:
        print(row["model"], row["base"]["correct"], row["guide"]["correct"], row["paired"])
