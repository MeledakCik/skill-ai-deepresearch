"""Regrade saved synthetic source without calling a model."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("benchmark_runner", HERE / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    tasks = {task["id"]: task for task in json.loads((HERE / "tasks.json").read_text(encoding="utf8"))}
    rows = [json.loads(line) for line in (args.run / "results.jsonl").read_text(encoding="utf8").splitlines()]
    seen = set()
    for row in rows:
        key = (row["id"], row["mode"])
        if key in seen or row["mode"] not in runner.MODES:
            raise SystemExit("Duplicate or invalid result")
        seen.add(key)
        source = row.get("source")
        if not isinstance(source, str) or not runner.validate_source(source):
            raise SystemExit("Missing or invalid source for " + str(key))
        if hashlib.sha256(source.encode("utf8")).hexdigest() != row.get("source_sha256"):
            raise SystemExit("Source digest mismatch")
        task = tasks[row["id"]]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / task["file"]).write_text(source, encoding="utf8")
            (root / "test_task.py").write_text(task["tests"], encoding="utf8")
            proc = subprocess.run([sys.executable, "-B", "-m", "unittest", "test_task"],
                                  cwd=root, capture_output=True, timeout=30)
        outcome = "pass" if proc.returncode == 0 else "fail"
        if outcome != row["outcome"]:
            raise SystemExit("Outcome mismatch for " + str(key))
    expected = {(task, mode) for task in tasks for mode in runner.MODES}
    if seen != expected:
        raise SystemExit("Incomplete pair set")
    print(f"Regraded {len(seen)} saved sources successfully")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
