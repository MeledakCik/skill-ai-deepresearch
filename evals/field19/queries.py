"""Ask for one SQLite aggregate per topic, with no example rows or reference results."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evals.field19 import run, score

TABLES = {"ci": "jobs(label TEXT, conclusion TEXT, seconds INTEGER)",
          "diff": "changes(additions INTEGER, deletions INTEGER)",
          "deps": "edges(direct_name TEXT, child_name TEXT)",
          "zip": "members(basename TEXT, original INTEGER, compressed INTEGER)",
          "budget": "docs(basename TEXT, bytes INTEGER)",
          "pairs": "ranks(a INTEGER, b INTEGER)"}
MODEL = "gpt-6-luna"


def ask(group, guided, *, override=None):
    guide = ""
    if guided:
        guide = run.GUIDES[group["skill"]] if override is None else override
    relation = TABLES[group["topic"]]
    return ("Write a single SQLite SELECT or nonrecursive WITH query, no tools or execution. "
            "Return only raw SQL without markdown or comments. Use the guide internally if included.\n" +
            guide + "\nDatabase has one table: " + relation + ". Each database represents ONE case. "
            "Return one row of three integers. Zero for empty counts/sums. For edges, each row maps "
            "a direct dependency to one second-level name, with NULL for an empty child list. "
            "Input order follows column order. " + group["instruction"])


def clean(text):
    sql = re.sub(r"^" + chr(96)*3 + r"(?:sql|sqlite)?\s*|\s*" + chr(96)*3 + "$", "", text.strip(), flags=re.I)
    sql = sql.rstrip(";").strip()
    if (not re.match(r"^(select|with)\s", sql, re.I) or len(sql) > 2200 or ";" in sql or "--" in sql
            or "/*" in sql or not sql.isascii() or re.search(r"\b(recursive|pragma|sqlite_\w+)\b", sql, re.I)):
        raise ValueError("Invalid SQL")
    return sql


def query(topic, data, sql):
    sql = clean(sql)
    if topic == "deps":
        data = [[name, child] for name, children in data.items() for child in (children or [None])]
    table = TABLES[topic]
    name = table.split("(")[0]
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE " + table)
        db.executemany("INSERT INTO " + name + " VALUES (" + ",".join(["?"] * (table.count(",")+1)) + ")", data)
        db.execute("PRAGMA query_only=ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 65536)
        db.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 4)
        db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 40)
        db.set_progress_handler(lambda: 1, 100000)
        def allow(action, first, second, database, source):
            # COUNT(*) on a transient CTE reports an empty column and no backing database.
            if (action == sqlite3.SQLITE_READ and database is None and second == ""
                    and first and not first.lower().startswith("sqlite_")):
                return sqlite3.SQLITE_OK
            if (action == sqlite3.SQLITE_SELECT or (action == sqlite3.SQLITE_READ and first == name)
                    or (action == sqlite3.SQLITE_FUNCTION and second in
                        ("sum", "max", "count", "coalesce", "min", "ceil", "ceiling", "round", "ifnull", "iif"))):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        db.set_authorizer(allow)
        rows = db.execute(sql).fetchmany(2)
        if len(rows) != 1 or len(rows[0]) != 3 or not all(type(n) is int for n in rows[0]):
            return []
        return list(rows[0])
    finally:
        db.close()


def generate(request, model=MODEL):
    start = monotonic()
    with TemporaryDirectory(prefix="field-sql-") as cwd:
        p = subprocess.run([shutil.which("codex"), "exec", "--ephemeral", "--skip-git-repo-check",
                            "--sandbox", "read-only", "--no-subagents", "--no-read-memories", "--ignore-user-config",
                            "--web-search", "disabled", "--json", "--model", model, "--effort", "low", "-"],
                           cwd=cwd, input=request, capture_output=True, encoding="utf8", timeout=120, check=True)
    events = [json.loads(s) for s in p.stdout.splitlines() if s.strip()]
    result = run.extract(events, [])
    if result["status"] in ("policy", "incomplete"):
        raise ValueError("Unexpected tool or incomplete response")
    messages = [e["item"]["text"] for e in events if e["type"] == "item.completed" and e["item"]["type"] == "agent_message"]
    try:
        sql = clean(messages[-1])
    except ValueError:
        sql = None
    return dict(sql=sql, usage=result["usage"], elapsed_ms=round((monotonic()-start)*1000),
                prompt_sha256=run.digest(request), model=model)


def evaluate(out, collect=False, *, model=MODEL, build_prompt=ask):
    list(run.batches())
    totals = {}
    for index, group in enumerate(json.loads((HERE / "cases.json").read_bytes())):
        topic = group["topic"]
        for mode in (("base", "guide") if index % 2 == 0 else ("guide", "base")):
            path = out / f"{topic}-{mode}.json"
            prompt = build_prompt(group, mode == "guide")
            if not path.exists() and collect:
                record = generate(prompt, model)
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes((json.dumps(record, indent=2) + "\n").encode())
                print(path.name, flush=True)
            record = json.loads(path.read_bytes(), object_pairs_hook=run.unique)
            score.require(record["model"] == model and record["prompt_sha256"] == run.digest(prompt))
            row = totals.setdefault(mode, dict(correct=0, attempts=0, queries=0, elapsed_ms=0, tokens=0, by_topic={}))
            row["elapsed_ms"] += record["elapsed_ms"]
            row["tokens"] += record["usage"]["input_tokens"] + record["usage"]["output_tokens"]
            row["queries"] += 1
            answers = {}
            for sample in group["items"]:
                try:
                    if record["sql"]:
                        answers[sample["id"]] = query(topic, sample["data"], record["sql"])
                except (sqlite3.Error, ValueError):
                    pass
            marks = score.mark(topic, group["items"], answers)
            row["by_topic"][topic] = sum(marks.values())
            row["correct"] += sum(marks.values())
            row["attempts"] += len(marks)
    return totals


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--collect", type=Path)
    args = p.parse_args()
    print(evaluate(args.collect or HERE / "sql", bool(args.collect)))
