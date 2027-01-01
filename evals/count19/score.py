"""Replay the recorded requests and compute exact marks separately from format validity."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.count19 import collect, fixtures
from evals.field19 import run
from evals.field19.score import require
from evals.math19 import domain, score as previous
from scripts import counting


def expected(topic, item):
    values = item["data"]
    if topic == "limits":
        scores = [score for active, score in values if active and score is not None]
        low = sum(value < 0 for value in scores)
        high = sum(value > 3 for value in scores)
        return [low, len(scores) - low - high, high]
    if topic == "membership":
        a, b, c = (set(values[key]) - {None} for key in "ABC")
        return [len(a - b - c), len(a & b), len((a & b) | (b & c) | (c & a))]
    if topic == "domain":
        return domain.TASKS[item["id"]][1]
    return previous.expected(topic, values)


def read_batch(folder, key, group, guided, effort, *, prompt=collect.request, oracle=expected):
    text, contract = prompt(group, guided)
    identity = collect.identity(text, contract, effort)
    record = previous.read(folder / (key + ".json"))
    path = folder / (key + ".failures")
    retries = [json.loads(line, object_pairs_hook=run.unique)
               for line in path.read_bytes().splitlines()] if path.exists() else []
    require(all(x["status"] == "incomplete" and x["answers"] == {} for x in retries))
    tokens = elapsed = 0
    for row in [*retries, record]:
        require(all(row[k] == val for k, val in identity.items()) and row["cli"] == record["cli"])
        require(type(row["elapsed_ms"]) is int and row["elapsed_ms"] > 0)
        elapsed += row["elapsed_ms"]
        if row["usage"] is None:
            require(row["status"] in ("incomplete", "policy"))
            continue
        for key in ("input_tokens", "output_tokens"):
            amount = row["usage"][key]
            require(type(amount) is int and amount >= 0)
            tokens += amount
    require(record["status"] in ("ok", "invalid", "policy"))
    valid = record["status"] == "ok"
    answers = record["answers"]
    ids = [x["id"] for x in group["items"]]
    if valid:
        counting.parse(json.dumps(answers), ids)
        require(all(abs(n) < 100000000 for row in answers.values() for n in row))
    else:
        require(answers == {})
    marks = {x["id"]: previous.classify(oracle(group["topic"], x), answers.get(x["id"]))
             for x in group["items"]}
    return dict(valid=valid, rejected=record["status"] == "policy", marks=marks, tokens=tokens, elapsed_ms=elapsed, cli=record["cli"],
                retries=len(retries))


def summarize(batches):
    marks, errors = {}, Counter()
    fields = [0, 0, 0]
    for batch in batches:
        for key, (flags, cause) in batch["marks"].items():
            require(key not in marks)
            marks[key] = all(flags)
            if not marks[key]:
                errors[cause] += 1
            for i, ok in enumerate(flags):
                fields[i] += int(ok)
    totals = {name: sum(b[name] for b in batches) for name in ("valid", "rejected", "tokens", "elapsed_ms", "retries")}
    correct = sum(marks.values())
    return dict(correct=correct, cases=len(marks), fields=sum(fields), per_field=fields, batches=len(batches),
                errors=dict(errors), tokens_per_correct=round(totals["tokens"]/correct, 1)
                if correct and not totals["retries"] and not totals["rejected"] else None, **totals), marks


def compare(pairs):
    base, a = summarize([row[False] for row in pairs])
    guide, b = summarize([row[True] for row in pairs])
    require(a.keys() == b.keys() and len(a) > 0)
    common = [k for pair in pairs if pair[False]["valid"] and pair[True]["valid"] for k in pair[False]["marks"]]
    return dict(base=base, guide=guide, gains=sum(b[k] and not a[k] for k in a),
                losses=sum(a[k] and not b[k] for k in a),
                comparable=dict(cases=len(common), base=sum(a[k] for k in common), guide=sum(b[k] for k in common)))


def evaluate(folder, effort):
    pairs, versions, keys, groups = {}, set(), set(), {}
    skills = {name: {} for name in domain.TASKS}
    for key, group, guided in collect.specs():
        require(key not in keys)
        keys.add(key)
        response = read_batch(folder, key, group, guided, effort)
        versions.add(response["cli"])
        label = group["items"][0]["id"]
        pairs.setdefault(label, {})[guided] = response
        groups[label] = group
        if group["split"] in ("domain", "new"):
            for x in group["items"]:
                name = x.get("skill", x["id"])
                result = skills[name].setdefault(group["topic"], {})
                result["guide" if guided else "base"] = (sum(response["marks"][x["id"]][0])
                                                        if response["valid"] else None)
    require(len(versions) == 1 and len(keys) == 120)
    require({p.stem for p in folder.glob("*.json")} == keys)
    require({p.stem for p in folder.glob("*.failures")} <= keys)
    require(all(set(row) == {"domain", "membership", "limits"} for row in skills.values()))
    primary = {k: g for k,g in groups.items() if g["split"] not in ("new", "domain")}
    sections = dict(main=compare([pairs[k] for k in primary]))
    for name in ("project", "domain", "new"):
        sections[name] = compare([pairs[k] for k,g in groups.items() if g["split"] == name])
    for method in ("classify", "sets"):
        sections[method] = compare([pairs[k] for k,g in primary.items() if g["method"] == method])
    topics = {topic: compare([pairs[k] for k,g in groups.items() if g["topic"] == topic])
              for topic in sorted({g["topic"] for g in groups.values()})}
    for topic in ("limits", "membership"):
        sections[topic] = topics[topic]
    for mode in ("base", "guide"):
        require([sections[s][mode]["cases"] for s in ("main", "new", "domain")] == [504,74,37])
        for topic in ("domain", "limits", "membership"):
            require(sum(r[topic][mode] == 3 for r in skills.values()) == sections[topic][mode]["correct"])
    return dict(effort=effort, cli=versions.pop(), sections=sections, topics=topics, skills=skills)


def follow_up(folder, cli):
    """Exploratory reuse of the new cases. Same low effort, changed batching AND rule."""
    matched, single = {}, {}
    for key, group, guided in collect.specs():
        if group["split"] == "new" and guided:
            batch = read_batch(folder / "low", key, group, guided, "low")
            matched.setdefault(group["topic"], []).append(batch)
    keys = set()
    for key, group, guided in collect.specs(single=True):
        batch = read_batch(folder / "single", key, group, guided, "low")
        require(batch["cli"] == cli)
        keys.add(key)
        single.setdefault(group["topic"], []).append(batch)
    require(len(keys) == 74 and keys == {p.stem for p in (folder / "single").glob("*.json")})
    require({p.stem for p in (folder / "single").glob("*.failures")} <= keys)
    results = {}
    for name in sorted(single):
        bulk, a = summarize(matched[name])
        alone, b = summarize(single[name])
        require(a.keys() == b.keys() and len(a) == 37)
        results[name] = dict(batch=bulk, single=alone, gains=sum(b[k] and not a[k] for k in a),
                             losses=sum(a[k] and not b[k] for k in a))
    return results


def report(folder):
    require(fixtures.generate() == fixtures.frozen())
    rows = [evaluate(folder / effort, effort) for effort in ("high", "low")]
    require(rows[0]["cli"] == rows[1]["cli"])
    return dict(version="19.3.0", model=collect.MODEL, new_sha256=(HERE / "new.sha256").read_text().strip(),
                runs=rows, follow_up=follow_up(folder, rows[0]["cli"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--runs", type=Path, default=HERE / "runs")
    opts = parser.parse_args()
    result = report(opts.runs)
    target = HERE / "report.json"
    if opts.write:
        target.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    require(previous.read(target) == result)
    for row in result["runs"]:
        for section, pair in row["sections"].items():
            print(row["effort"], section, pair["base"]["correct"], pair["guide"]["correct"], pair["guide"]["cases"])
