"""Recompute every numerical field from saved observations. No model is used to grade."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.field19 import score as project, run
from evals.field19.score import require
from evals.math19 import collect, controls, suite
from scripts import mental_math


def expected(topic, x):
    if topic in suite.LEGACY:
        return project.expected(topic, x)
    if topic == "ranks":
        return [sum(a > b for a, b in x), sum(a < b for a, b in x), sum(a == b for a, b in x)]
    if topic == "distinct":
        a, b = map(set, x)
        return [len(a-b), len(b-a), len(a & b)]
    if topic == "ceil":
        return [sum(x), sum((n+6)//7 for n in x), (sum(x)+6)//7]
    if topic == "ratio":
        a, b = x
        delta = Fraction((b-a)*100, a)
        require(delta.denominator == 1)
        return [b-a, int(delta), 100-b]
    if topic == "net":
        a, b = map(sum, zip(*x))
        return [a, b, a-b]
    if topic == "time":
        h, m, s = x
        return [h*3600 + m*60 + s, h*60 + m, s]
    if topic == "cut":
        return [sum(i < 100 for i in x), x.count(100), sum(i > 100 for i in x)]
    if topic == "locale":
        a, b = (int(s.replace(".", "").replace(",", "")) for s in x)
        return [a, b, a+b]
    if topic == "mean":
        require(sum(x) % len(x) == 0)
        return [sum(x), sum(x)//len(x), median(x)]
    if topic == "stock":
        total, unit, sold = x
        left = total-unit*sold
        return [sold*unit, left, left//unit]
    if topic == "weighted":
        weights = sum(w for _, w in x)
        total = sum(a*w for a, w in x)
        require(total % weights == 0)
        return [weights, total, total//weights]
    raise ValueError(topic)


def classify(truth, answer):
    if answer is None:
        return [False]*3, "invalid"
    require(type(answer) is list and len(answer) == 3 and all(type(n) is int for n in answer))
    marks = [a == b for a, b in zip(truth, answer)]
    if all(marks):
        return marks, "correct"
    if sorted(truth) == sorted(answer):
        return marks, "permutation"
    if all(abs(a) == abs(b) for a, b in zip(truth, answer)):
        return marks, "sign"
    if max(abs(a-b) for a, b in zip(truth, answer)) == 1:
        return marks, "off_by_one"
    return marks, "one_field" if sum(marks) == 2 else "multiple_fields"


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=run.unique)


def grade(g, record):
    require(record["status"] in {"ok", "invalid"})
    answers = record["answers"]
    ids = {x["id"] for x in g["items"]}
    require(len(ids) == len(g["items"]) and set(answers) == (ids if record["status"] == "ok" else set()))
    return {x["id"]: classify(expected(g["topic"], x["data"]), answers.get(x["id"])) for x in g["items"]}


def summarize(rows):
    cases = {}
    errors = Counter()
    tokens = ms = retries = 0
    correct_fields = [0]*3
    for g, item, failures in rows:
        marked = grade(g, item)
        require(not set(marked).intersection(cases))
        for key, (marks, tag) in marked.items():
            cases[key] = all(marks)
            for i, value in enumerate(marks):
                correct_fields[i] += int(value)
            if tag != "correct":
                errors[tag] += 1
        retries += len(failures)
        for response in [*failures, item]:
            require(type(response["elapsed_ms"]) is int and response["elapsed_ms"] > 0)
            ms += response["elapsed_ms"]
            if response["usage"] is None:
                require(response["status"] == "incomplete")
                continue
            for k in ("input_tokens", "output_tokens"):
                val = response["usage"][k]
                require(type(val) is int and val >= 0)
                tokens += val
    correct = sum(cases.values())
    return dict(correct=correct, cases=len(cases), fields=sum(correct_fields), per_field=correct_fields,
                errors=dict(errors), tokens=tokens, elapsed_ms=ms, retries=retries,
                tokens_per_correct=round(tokens/correct, 1) if correct and not retries else None), cases


def compare(groups):
    base, a = summarize(groups[False])
    guide, b = summarize(groups[True])
    require(a.keys() == b.keys())
    gains = [k for k in a if b[k] and not a[k]]
    losses = [k for k in a if a[k] and not b[k]]
    return dict(base=base, guide=guide, gains=len(gains), losses=len(losses))


def evaluate(folder, model, *, medium=False):
    logs, versions = {}, set()
    for key, group, guided in collect.requests():
        if medium and group["split"] != "project":
            continue
        record = read(folder / (key + ".json"))
        failed = folder / (key + ".failures")
        failures = [json.loads(line, object_pairs_hook=run.unique) for line in failed.read_bytes().splitlines()] if failed.exists() else []
        require(all(x["status"] == "incomplete" and not x["answers"] for x in failures))
        for item in [*failures, record]:
            require(item.get("effort", "low") == ("medium" if medium else "low"))
            require(item["model"] == model and item["prompt_sha256"] == run.digest(collect.prompt(group, guided, model)))
            versions.add(item["cli"])
        logs[key] = (group, record, failures)
    require(len(versions) == 1 and set(logs) == {p.stem for p in folder.glob("*.json")})
    def subset(field=None, value=None):
        return {flag:[row for key, row in logs.items() if key.endswith("-guide" if flag else "-base")
                      and (not field or row[0][field] == value)] for flag in (False, True)}
    def by(field):
        return {tag:compare(subset(field, tag)) for tag in sorted({g[field] for g, _, _ in logs.values()})}
    results = compare(subset())
    if medium:
        require(results["base"]["cases"] == results["guide"]["cases"] == 108)
        return dict(model=model, cli=versions.pop(), project=results, topic=by("topic"))
    require(results["base"]["cases"] == results["guide"]["cases"] == 504)
    sizes = []
    for size in collect.SIZES:
        key = "ranks-en-01-guide" if size == 12 else f"probe-1-{size}"
        rows = [logs[key], logs[f"probe-2-{size}"]]
        left, right = [r["answers"] for _, r, _ in rows]
        stable = sum(left[x] == right[x] for x in left.keys() & right.keys())
        sizes.append(dict(size=size, stable=stable, runs=[summarize([row])[0] for row in rows]))
    splits = by("split")
    category = by("topic")
    prior = next(r for r in read(HERE.parent / "focus19/report.json")["runs"] if r["model"] == model)
    for mode in ("guide", "base"):
        require(sum(s[mode]["correct"] for s in splits.values()) == results[mode]["correct"])
    return dict(model=model, cli=versions.pop(), profile=mental_math.PROFILES[model], overall=results,
                split=splits, topic=category, language=by("lang"), batches=sizes,
                previous=dict(base=prior["base"]["correct"], guide=prior["guide"]["correct"]),
                sql=dict(base=prior["sql"]["base"]["correct"], guide=prior["sql"]["guide"]["correct"]))


def report(folder):
    skills = controls.check()
    rows = [evaluate(folder / name, name) for name in collect.MODELS]
    medium = evaluate(folder / "medium" / "gpt-6-luna", "gpt-6-luna", medium=True)
    require(medium["cli"] == rows[1]["cli"])
    return dict(version="19.2.0", previous_version="19.1.0", cases=504, fields=1512,
                medium=medium,
                checks=sum(s["checks"] for s in skills.values()), skills=skills,
                cases_sha256=(HERE / "cases.sha256").read_text().strip(), runs=rows)


def regression(current, frozen):
    """Report each failing dimension independently. Never trade field losses for lower latency."""
    failures = []
    require(current["cases_sha256"] == frozen["cases_sha256"])
    require({r["model"] for r in current["runs"]} == {r["model"] for r in frozen["runs"]})
    for now in current["runs"]:
        old = next(r for r in frozen["runs"] if r["model"] == now["model"])
        require(now["split"].keys() == old["split"].keys())
        require(now["profile"] == old["profile"])
        for tag, segment in now["split"].items():
            new, ref = segment["guide"], old["split"][tag]["guide"]
            require(new["cases"] == ref["cases"])
            for name in ("correct", "fields"):
                if new[name] < ref[name]:
                    failures.append([now["model"], tag, name])
    return failures


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path, default=HERE / "runs")
    p.add_argument("--write", action="store_true")
    p.add_argument("--compare", type=Path)
    args = p.parse_args()
    data = report(args.folder)
    dest = HERE / "report.json"
    if args.compare:
        failures = regression(data, read(args.compare))
        print(failures)
        sys.exit(int(bool(failures)))
    if args.write:
        dest.write_bytes((json.dumps(data, indent=2)+"\n").encode())
    require(data == read(dest))
    for r in data["runs"]:
        print(r["model"], r["overall"])
