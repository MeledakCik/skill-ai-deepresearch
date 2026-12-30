"""Blind plan retrieval. Inference never reads the answer key. Scoring is a separate command."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from scripts import sync

HOSTS = {"codex": ".agents/skills", "claude": ".claude/skills"}
KEYS = sorted(sync.SKILLS)
FROZEN = "a012fba84b0f00664f0102ea6916dff362563ab2f4142ced72b277710c03e901"


def tasks():
    raw = (HERE / "holdout.jsonl").read_text("utf8")
    if sha256(raw.encode()).hexdigest() != FROZEN:
        raise ValueError("Frozen exercise set changed")
    return list(map(json.loads, raw.splitlines()))


def options(host, condition):
    # Both conditions see the same anonymous action choices. Only the guided index sees the guide context.
    for name in KEYS:
        action = sync.SKILL_CHECKS[name]["action"]
        if condition == "base":
            yield action
        else:
            body = (ROOT / HOSTS[host] / name / "SKILL.md").read_text("utf8")
            contract = next(line for line in body.splitlines() if line.startswith("**Scope.**"))
            yield contract + " " + action + " " + sync.SKILL_CHECKS[name]["verify"]


def matrix():
    for model in ("mini", "multi"):
        for host in HOSTS:
            for condition in ("base", "guided"):
                yield model, host, condition


def run(lab):
    import numpy as np
    from evals.precision.models import encoder
    inputs = tasks()
    loaded = None
    runs = []
    for model, host, condition in matrix():
        if loaded != model:
            encode = encoder(lab, model)
            loaded = model
            encode("warm up")
        started = perf_counter()
        vectors, sizes = zip(*(encode(text) for text in options(host, condition)))
        index = np.stack(vectors)
        build_ms = round(1000 * (perf_counter() - started), 3)
        rows = []
        for job in inputs:
            start = perf_counter()
            vec, size = encode(job["prompt"])
            order = np.argsort(-(index @ vec), kind="stable")
            rows.append([job["id"], [KEYS[i] for i in order[:3]], size, round(1000 * (perf_counter() - start), 3)])
        runs.append(dict(model=model, host=host, condition=condition, index_tokens=sum(sizes),
                         build_ms=build_ms, rows=rows))
        print(model, host, condition, len(rows), flush=True)
    (HERE / "predictions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in runs), "utf8")


def score():
    jobs = tasks()
    labels = json.loads((HERE / "answer_key.json").read_text("utf8"))
    if (len(jobs) < 100 or len({j["prompt"] for j in jobs}) != len(jobs)
            or set(labels) != {j["id"] for j in jobs} or set(labels.values()) != set(KEYS)):
        raise ValueError("Incomplete holdout")
    runs = list(map(json.loads, (HERE / "predictions.jsonl").read_text("utf8").splitlines()))
    if [(r["model"], r["host"], r["condition"]) for r in runs] != list(matrix()):
        raise ValueError("Incomplete benchmark")
    per_skill = {k: {"base": 0, "guided": 0, "attempts_per_condition": 0, "guided_ms": 0,
                     "guided_tokens": 0, "selected": 0} for k in KEYS}
    stats = []
    for r in runs:
        rows = r["rows"]
        if [row[0] for row in rows] != [j["id"] for j in jobs]:
            raise ValueError("Unmatched run")
        first = top3 = tokens = 0
        rr = runtime = 0.
        for key, choices, size, ms in rows:
            if len(choices) != 3 or len(set(choices)) != 3 or set(choices) - set(KEYS) or size <= 0 or ms < 0:
                raise ValueError("Invalid prediction")
            expected = labels[key]
            ok = choices[0] == expected
            first += ok
            tokens += size
            runtime += ms
            if expected in choices:
                top3 += 1
                rr += 1 / (1 + choices.index(expected))
            target = per_skill[expected]
            target[r["condition"]] += int(ok)
            if r["condition"] == "guided":
                target["attempts_per_condition"] += 1
                target["guided_tokens"] += size
                target["guided_ms"] = round(target["guided_ms"] + ms, 3)
                per_skill[choices[0]]["selected"] += 1
        stats.append(dict(model=r["model"], host=r["host"], condition=r["condition"], first=first,
                          top3=top3, mrr3=round(rr / len(rows), 4), query_tokens=tokens,
                          index_tokens=r["index_tokens"], build_ms=r["build_ms"],
                          query_ms=round(runtime, 3), api_cost_usd=0, compute_cost_usd=None))
    _, version = sync.frontmatter(sync.SRC.read_text("utf8"))
    return dict(version=version, measured_version="19.0.0", tasks=len(jobs), evaluation="closed-set action retrieval",
                tasks_sha256=FROZEN, runs=stats, skills=per_skill)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--score", action="store_true")
    args = parser.parse_args()
    if args.run:
        run(args.run)
    else:
        report = score()
        output = HERE / "report.json"
        if args.score:
            output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
        elif report != json.loads(output.read_text("utf8")):
            sys.exit("Stale benchmark")
        for line in report["runs"]:
            print(line["model"], line["host"], line["condition"], line["first"], line["top3"])
