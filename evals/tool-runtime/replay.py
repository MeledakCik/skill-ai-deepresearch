"""Replay recorded local tool actions and verify recorded state without a model."""
import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("tool_runtime", HERE / "runtime.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.run / "manifest.json").read_text(encoding="utf8"))
    suite = manifest.get("suite", "pilot")
    file = {"pilot": "tasks.json", "challenge": "challenge-tasks.json", "holdout": "holdout-tasks.json"}[suite]
    import hashlib
    data = (HERE / file).read_text(encoding="utf8")
    if hashlib.sha256(data.encode("utf8")).hexdigest() != manifest["tasks_sha256"]:
        raise SystemExit("Task digest mismatch")
    tasks = {t["id"]: t for t in json.loads(data)}
    rows = [json.loads(line) for line in (args.run / "results.jsonl").read_text(encoding="utf8").splitlines()]
    seen = set()
    for row in rows:
        key = (row["id"], row["mode"])
        if key in seen:
            raise SystemExit("Duplicate result")
        seen.add(key)
        with tempfile.TemporaryDirectory() as tmp:
            state = module.Runtime(tasks[row["id"]], tmp)
            for event in row["trace"]:
                action = event["action"]
                if action.get("tool") == "reference":
                    continue
                observed = state.act(action)
                if observed != event["observation"]:
                    raise SystemExit("Observation mismatch: " + str(key))
            if state.grade() != row["checks"] or state.flags != row["policy_flags"]:
                raise SystemExit("State mismatch: " + str(key))
    if seen != {(task, mode) for task in tasks for mode in manifest["modes"]}:
        raise SystemExit("Incomplete pair set")
    print("Replayed", len(rows), "task traces")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
