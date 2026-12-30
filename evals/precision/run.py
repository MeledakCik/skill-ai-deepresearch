"""Replay routing evidence and run the planner on each case. No network or model call."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from scripts import sync, task_plan

FROZEN = "e70c64e7ff31a3eec1b953087627b71b191295a5087aa961f31dd3230b37b1eb"
MODES = ("name", "full", "adaptive")


def cases():
    raw = (HERE / "cases.jsonl").read_text(encoding="utf8")
    if hashlib.sha256(raw.encode()).hexdigest() != FROZEN:
        raise ValueError("Changed evaluation cases. Version a new suite to revise the frozen inputs.")
    return list(map(json.loads, raw.splitlines()))


def fixture(row):
    data = deepcopy(task_plan.EXAMPLE)
    data["task"] = row["prompt"]
    data["scope"] = "fixture/" + row["owner"]
    kind = row["kind"]
    if kind == "normal-id":
        data["observations"] = [dict(task=data["task"], scope=data["scope"], revision="r2",
                                     verified=True, covers_task=True, source="sheet:5")]
    elif kind == "normal-alt":
        data.update(complex=True)
    elif kind == "conflict":
        data.update(conflict=True)
    elif kind == "complex":
        data.update(effect="write", operation=row["id"], receipt="unknown", approved=True)
    elif kind == "ambiguous":
        data.update(ambiguous=True)
    elif kind == "recovery":
        data.update(failed=["structured"])
    elif kind == "denied":
        data.update(denied=True)
    elif kind == "budget":
        data["budget"].update(tokens=600, reserve=600)
        data.update(simple=True)
    return data


def summarize(tasks, results, mode):
    matches = [(row["route"], results[row["id"]][mode]) for row in tasks]
    return {"attempts": len(matches), "first": sum(key == order[0] for key, order in matches),
            "top3": sum(key in order for key, order in matches)}


def aggregate(rows, key):
    model = json.loads((HERE / (key + ".json")).read_text(encoding="utf8"))
    results = model["results"]
    if set(results) != {r["id"] for r in rows}:
        raise ValueError("Missing or extra predictions")
    for predictions in results.values():
        for mode in MODES:
            ranking = predictions[mode]
            if len(ranking) != 3 or len(set(ranking)) != 3 or set(ranking) - sync.SKILLS.keys():
                raise ValueError("Invalid ranking")
    for mode in MODES:
        for lang in ("id", "en"):
            docs = []
            for name in sorted(sync.SKILLS):
                text = name.replace("-", " ")
                if mode == "full":
                    text += ". " + sync.SKILLS[name]["description"]
                elif mode == "adaptive":
                    text += ". " + sync.FOCUS[name][lang]
                docs.append(text)
            if hashlib.sha256("\n".join(docs).encode()).hexdigest() != model["index"][mode][lang]["sha256"]:
                raise ValueError("Index changed. Repeat the offline model runs.")
    sets = {"all": rows, **{lang: [r for r in rows if r["language"] == lang] for lang in ("id", "en")}}
    sets["near"] = [r for r in rows if r["kind"] == "near"]
    stats = {group: {m: summarize(subset, results, m) for m in MODES} for group, subset in sets.items()}
    return dict(model=model["model"], revision=model["revision"], groups=stats,
                index_tokens={m: {lang: model["index"][m][lang]["index_tokens"]
                                  for lang in ("id", "en")} for m in MODES}), results


def evaluate():
    rows = cases()
    baseline = json.loads((HERE / "baseline.json").read_text(encoding="utf8"))
    _, version = sync.frontmatter(sync.SRC.read_text(encoding="utf8"))
    models, records = {}, {}
    for key in ("mini", "multi"):
        models[key], records[key] = aggregate(rows, key)
    decisions = Counter()
    reviews, details = [], {}
    agreed = correct = 0
    for name in sorted(sync.SKILLS):
        subset = [r for r in rows if r["owner"] == name]
        body = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf8")
        if not all(sync.FOCUS[name][k] in body for k in ("quick", "deep")):
            raise ValueError("Stale guidance for " + name)
        details[name] = {"previous": baseline["characters"][name], "current": len(body),
                         "routing": {k: {m: summarize(subset, rec, m)["first"] for m in MODES}
                                     for k, rec in records.items()}}
    for row in rows:
        result = task_plan.plan(fixture(row))
        if (result["depth"], result["next"]) != (row["depth"], row["decision"]):
            raise ValueError("Planner mismatch for " + row["id"])
        if row["kind"] == "recovery" and result.get("route") != "screen":
            raise ValueError("Repeated failed route")
        decisions[result["next"]] += 1
        picks = [rec[row["id"]]["adaptive"][0] for rec in records.values()]
        if picks[0] == picks[1]:
            agreed += 1
            correct += int(picks[0] == row["route"])
        if any(pick != row["route"] for pick in picks):
            reviews.append({"id": row["id"], "expected": row["route"], "mini": picks[0], "multi": picks[1]})
    report = dict(version=version, baseline=baseline["version"], scenarios=len(rows),
                  families=len(set(r["family"] for r in rows)), planner=dict(decisions), models=models,
                  agreement=dict(same=agreed, correct=correct), review=len(reviews), skills=details)
    return report, reviews


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    report, reviews = evaluate()
    for name, data in (("report.json", report), ("review.json", reviews)):
        target = HERE / name
        if args.write:
            target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
        elif json.loads(target.read_text("utf8")) != data:
            parser.error(f"Stale {name}")
    print(report["scenarios"], "planner decisions,", report["families"], "families,", len(reviews), "routing reviews")
    for key, stats in report["models"].items():
        print(key, stats["groups"]["all"])


if __name__ == "__main__":
    main()
