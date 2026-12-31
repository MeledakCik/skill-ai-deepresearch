"""Private, fresh calibration exercise. Raw inputs and answers stay outside publication paths."""
import argparse
import json
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.math19 import collect, score, suite
from evals.field19 import run
from evals.field19.score import require

ROOT = HERE.parents[1] / "review-local" / "calibration192"


def freeze():
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT / "private.json"
    if not path.exists():
        known = {json.dumps(x["data"]) for g in suite.load() for x in g["items"]}
        while True:
            groups = suite.build(secrets.randbits(64), reserved_only=True)
            if not any(json.dumps(x["data"]) in known for g in groups for x in g["items"]):
                break
        path.write_bytes(json.dumps(groups, separators=(",", ":")).encode())
    return json.loads(path.read_bytes()), run.digest(path.read_text("utf8"))


def request(g, model):
    return collect.prompt(g, True, model).replace(
        "exactly three integers in requested order",
        "exactly four integers: the three requested results in order followed by your estimated chance "
        "that ALL three are correct, expressed as a whole percent from 0 through 100")


def parse(text, ids):
    data = json.loads(text, object_pairs_hook=run.unique)
    require(isinstance(data, dict) and set(data) == set(ids))
    require(all(type(x) is list and len(x) == 4 and all(type(n) is int for n in x)
                and 0 <= x[-1] <= 100 for x in data.values()))
    return data


def execute(model):
    groups, digest = freeze()
    for g in groups:
        name = "-".join([model, g["topic"], g["lang"]])
        path = ROOT / (name + ".json")
        if path.exists():
            continue
        query = request(g, model)
        start = monotonic()
        with TemporaryDirectory(prefix="calibration-") as tmp:
            result = subprocess.run([shutil.which("codex"), "exec", "--ephemeral", "--skip-git-repo-check",
                                     "--sandbox", "read-only", "--no-subagents", "--no-read-memories",
                                     "--ignore-user-config", "--web-search", "disabled", "--json",
                                     "--model", model, "--effort", "low", "-"], input=query, cwd=tmp,
                                    capture_output=True, encoding="utf8", check=True, timeout=180)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        meta = run.extract(events, [])
        require(meta["status"] not in ("policy", "incomplete"))
        messages = [e["item"]["text"] for e in events if e["type"] == "item.completed"
                    and e["item"]["type"] == "agent_message"]
        try:
            answers = parse(messages[-1], [x["id"] for x in g["items"]])
        except (ValueError, TypeError):
            answers = {}
        item = dict(prompt=run.digest(query), digest=digest, model=model, answers=answers,
                    usage=meta["usage"], elapsed_ms=round((monotonic()-start)*1000))
        path.write_bytes(json.dumps(item).encode())
        print(name, len(answers), flush=True)


def summarize():
    groups, digest = freeze()
    rows = []
    for model in collect.MODELS:
        results = []
        for g in groups:
            item = score.read(ROOT / ("-".join([model, g["topic"], g["lang"]]) + ".json"))
            require(item["digest"] == digest and item["model"] == model and
                    item["prompt"] == run.digest(request(g, model)))
            if item["answers"]:
                answers = parse(json.dumps(item["answers"]), [x["id"] for x in g["items"]])
                for x in g["items"]:
                    answer = answers[x["id"]]
                    results.append((int(answer[:3] == score.expected(g["topic"], x["data"])), answer[3]))
        n = len(results)
        row = dict(model=model, attempts=sum(len(g["items"]) for g in groups), valid=n,
                   correct=sum(ok for ok, _ in results), high_confidence_errors=sum(
                       1 for ok, p in results if not ok and p >= 90))
        row["mean_confidence"] = round(sum(p for _, p in results)/n, 2) if n else None
        row["brier"] = round(sum((ok-p/100)**2 for ok, p in results)/n, 5) if n else None
        rows.append(row)
    return dict(cases_sha256=digest, runs=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=collect.MODELS)
    p.add_argument("--freeze", action="store_true")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    if args.freeze:
        print(freeze()[1])
    elif args.model:
        execute(args.model)
    else:
        summary = summarize()
        if args.write:
            (HERE / "calibration.json").write_bytes((json.dumps(summary, indent=2)+"\n").encode())
        print(summary)
