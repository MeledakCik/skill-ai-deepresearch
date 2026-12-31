"""Isolated paired model exercise. No answer key, network tools or source checkout in the working directory."""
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
from evals.math19 import suite
from evals.field19 import run
from scripts import mental_math

SIZES = (1, 3, 5, 9, 12)
MODELS = ("gpt-5.6-luna", "gpt-6-luna")


def requests():
    groups = suite.load()
    for i, group in enumerate(groups):
        key = group["items"][0]["id"]
        for guide in (bool(i % 2), not bool(i % 2)):
            yield key + ("-guide" if guide else "-base"), group, guide
    # Nested identical prefixes of one public workload, two observations of each size.
    group = next(g for g in groups if g["lang"] == "en" and g["topic"] == "ranks")
    for rep in (1, 2):
        for size in (SIZES if rep == 1 else reversed(SIZES)):
            if rep == 1 and size == 12:
                continue
            yield f"probe-{rep}-{size}", dict(group, items=group["items"][:size]), True


def prompt(group, guided, model):
    text = ""
    if guided:
        task = dict(task=group["instruction"], effect="read", math_method=group["method"], model=model,
                    math_profile="experiment")
        text = mental_math.draft(task, "standard", 1024)["instructions"]
    return run.prompt(group, group["items"], guided, override=text)


def collect(model, folder, workers, *, effort="low", cases=requests, build_prompt=prompt):
    cli = shutil.which("codex")
    version = subprocess.check_output([cli, "--version"], text=True).strip()
    target = folder / model
    target.mkdir(exist_ok=True, parents=True)

    def issue(spec):
        key, group, guided = spec
        query = build_prompt(group, guided, model)
        path = target / (key + ".json")
        if path.exists():
            previous = json.loads(path.read_bytes())
            if previous["prompt_sha256"] != run.digest(query) or previous.get("effort", "low") != effort:
                raise ValueError("Changed prompt")
            return
        start = monotonic()
        record = run.extract([], [])
        with TemporaryDirectory(prefix="number-run-") as tmp:
            try:
                p = subprocess.run([cli, "exec", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
                                    "--no-subagents", "--no-read-memories", "--ignore-user-config", "--web-search",
                                    "disabled", "--json", "--model", model, "--effort", effort, "-"],
                                   input=query, capture_output=True, encoding="utf8", cwd=tmp, timeout=160)
                events = [json.loads(line) for line in p.stdout.splitlines() if line.strip()]
                if not p.returncode:
                    record = run.extract(events, [x["id"] for x in group["items"]])
            except (subprocess.TimeoutExpired, ValueError):
                pass
        record.update(model=model, cli=version, elapsed_ms=round((monotonic()-start)*1000),
                      prompt_sha256=run.digest(query))
        if effort != "low":
            record["effort"] = effort
        state = record["status"]
        print(model, key, state, record["elapsed_ms"], flush=True)
        if state in ("incomplete", "policy"):
            with (target / (key + ".failures")).open("ab") as out:
                out.write((json.dumps(record) + "\n").encode())
            raise RuntimeError("No scoreable response. Inspect host or policy.")
        with path.open("xb") as out:
            out.write((json.dumps(record, separators=(",", ":")) + "\n").encode())

    # Keep paired conditions serial for each group, alternate order by group.
    specs = [s for s in cases() if effort == "low" or s[1]["split"] == "project"]
    def pair(start):
        for spec in specs[start:start+2]:
            issue(spec)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for start in range(0, len(specs), 2*workers):
            list(executor.map(pair, range(start, min(start+2*workers, len(specs)), 2)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("--workers", type=int, default=1, choices=(1, 2, 3))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--project-medium", action="store_true", help="Collect the separate GPT-6 project probe")
    args = parser.parse_args()
    if args.project_medium and args.model != "gpt-6-luna":
        parser.error("The project probe is scoped to GPT-6")
    collect(args.model, args.out / "medium" if args.project_medium else args.out, args.workers,
            effort="medium" if args.project_medium else "low")
