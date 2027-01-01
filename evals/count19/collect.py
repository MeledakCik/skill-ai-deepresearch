"""Matched, tool-free GPT-6 requests. No scorer in the temporary working directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from evals.count19 import fixtures
from evals.field19 import run
from scripts import counting, mental_math, tool_policy

MODEL = "gpt-6-luna"


def specs(single=False):
    if single:
        for group in fixtures.frozen():
            for item in group["items"]:
                variant = "bands" if group["topic"] == "limits" else "membership"
                yield item["id"] + "-single", dict(group, items=[item], variant=variant), True
        return
    for n, group in enumerate(fixtures.groups()):
        for guided in (bool(n % 2), not bool(n % 2)):
            yield group["items"][0]["id"] + ("-guide" if guided else "-base"), group, guided


def request(g, guided):
    items = g["items"]
    ids = [x["id"] for x in items]
    guide, contract = "", None
    if guided:
        contract = counting.schema(ids)
        if g["method"] == "domain":
            guide = counting.CUE + " " + counting.FORMAT
            items = [dict(x, data=tool_policy.NUMERICAL_CHECKS[x["id"]] + " " + x["data"]) for x in items]
        else:
            guide = counting.instructions(g["instruction"], g["method"], mental_math.RULES[g["method"]], g.get("variant"))
    return run.prompt(g, items, guided, override=guide), contract


def identity(text, contract, effort):
    return dict(model=MODEL, effort=effort, prompt_sha256=run.digest(text),
                schema_sha256=run.digest(json.dumps(contract, sort_keys=True)) if contract else None)


def extract(events, ids):
    result = run.extract(events, ids)
    if result["status"] == "policy":
        result["unexpected"] = sorted({e["item"]["type"] for e in events
                                      if e["type"] in ("item.started", "item.completed")
                                      and e["item"]["type"] not in ("agent_message", "reasoning")})
    if result["status"] in ("incomplete", "policy"):
        return result
    raw = [e["item"]["text"] for e in events if e["type"] == "item.completed"
           and e["item"]["type"] == "agent_message"][-1]
    try:
        answers = counting.parse(raw, ids)
    except ValueError:
        result.update(status="invalid", answers={}, error="invalid_contract")
    else:
        if result["status"] != "ok" or answers != result["answers"]:
            result.update(status="invalid", answers={}, error="integer_range")
    return result


def collect(out, workers=2, effort="high", split=None, single=False, *, cases=specs, prompt=request):
    cli = shutil.which("codex")
    version = subprocess.check_output([cli, "--version"], text=True).strip()
    out.mkdir(parents=True, exist_ok=True)

    def issue(spec):
        key, group, guided = spec
        text, contract = prompt(group, guided)
        expected = identity(text, contract, effort)
        dest = out / (key + ".json")
        if dest.exists():
            row = json.loads(dest.read_bytes(), object_pairs_hook=run.unique)
            if any(row.get(k) != v for k, v in expected.items()) or row["cli"] != version:
                raise ValueError("Snapshot differs")
            return
        start = monotonic()
        result = run.extract([], [])
        with TemporaryDirectory(prefix="count19-") as tmp:
            args = [cli, "exec", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
                    "--no-subagents", "--no-read-memories", "--ignore-user-config", "--web-search", "disabled",
                    "--json", "--model", MODEL, "--effort", effort]
            if contract:
                file = Path(tmp) / "output.json"
                file.write_text(json.dumps(contract), "utf8")
                args.extend(["--output-schema", str(file)])
            try:
                p = subprocess.run([*args, "-"], cwd=tmp, input=text, encoding="utf8", capture_output=True, timeout=210)
                events = [json.loads(s) for s in p.stdout.splitlines() if s.strip()]
                result = extract(events, [x["id"] for x in group["items"]])
                if p.returncode and result["status"] != "policy":
                    result.update(status="incomplete", answers={})
            except (subprocess.TimeoutExpired, ValueError):
                pass
        result.update(expected, cli=version, elapsed_ms=round((monotonic()-start)*1000))
        print(key, result["status"], result["elapsed_ms"], flush=True)
        if result["status"] == "incomplete":
            with (out / (key + ".failures")).open("ab") as f:
                f.write((json.dumps(result)+"\n").encode())
            raise RuntimeError("Incomplete request")
        if result["status"] == "policy":
            print("Rejected", key, result["unexpected"], flush=True)
        with dest.open("xb") as f:
            f.write((json.dumps(result, separators=(",", ":"))+"\n").encode())

    def pair(spec):
        for entry in spec:
            issue(entry)
    tests = [spec for spec in cases(single) if not split or spec[1]["split"] == split]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        step = 1 if single else 2
        for _ in pool.map(pair, [tests[n:n+step] for n in range(0, len(tests), step)]):
            pass


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=2, choices=(1,2,3))
    p.add_argument("--effort", choices=("low","high"), default="high")
    p.add_argument("--split", choices=("project","domain","synthetic","reserved","new"))
    p.add_argument("--single", action="store_true", help="Follow-up on the 74 new cases separately")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    collect(a.out, a.workers, a.effort, a.split, a.single)
