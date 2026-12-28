#!/usr/bin/env python3
"""Run an isolated routing adapter against the separately labeled holdout set."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
import random
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import uuid
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOLDOUT = HERE / "holdout-v2"
PROMPTS_PATH = HOLDOUT / "prompts.jsonl"
LABELS_PATH = HOLDOUT / "labels.jsonl"
SAFE_BASE_ENV = (
    "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR",
    "USERPROFILE", "APPDATA", "LOCALAPPDATA", "HOMEDRIVE", "HOMEPATH",
    "VIRTUAL_ENV", "PYTHONPATH",
)
ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class DataError(ValueError):
    pass


def read_jsonl(path: Path, fields: set[str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise DataError(f"cannot read {path.name}") from exc
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DataError(f"invalid JSON in {path.name} line {line_number}") from exc
        if not isinstance(record, dict) or set(record) != fields:
            raise DataError(f"invalid fields in {path.name} line {line_number}")
        records.append(record)
    return records


def load_holdout() -> tuple[list[dict[str, str]], dict[str, str], list[str]]:
    prompts = read_jsonl(PROMPTS_PATH, {"id", "prompt"})
    label_rows = read_jsonl(LABELS_PATH, {"id", "expected_skill"})
    if not prompts or len(prompts) != len(label_rows):
        raise DataError("holdout prompt and label counts must be equal and non-zero")
    prompt_ids = [item["id"] for item in prompts]
    label_ids = [item["id"] for item in label_rows]
    if any(not isinstance(item, str) or not item.strip() for item in prompt_ids + label_ids):
        raise DataError("holdout IDs must be non-empty strings")
    if len(prompt_ids) != len(set(prompt_ids)) or len(label_ids) != len(set(label_ids)):
        raise DataError("holdout IDs must be unique in each file")
    if set(prompt_ids) != set(label_ids):
        raise DataError("holdout prompt and label IDs must match exactly")
    if any(not isinstance(item["prompt"], str) or not item["prompt"].strip() for item in prompts):
        raise DataError("holdout prompts must be non-empty strings")

    sys.path.insert(0, str(ROOT))
    try:
        from scripts import sync  # type: ignore[import-not-found]
    except ImportError as exc:
        raise DataError("cannot load the skill registry") from exc
    skills = [*sync.SKILLS, "no_skill", "clarify"]
    labels = {item["id"]: item["expected_skill"] for item in label_rows}
    unknown_skills = sorted(set(labels.values()) - set(skills))
    if unknown_skills:
        raise DataError(f"holdout contains unknown skill labels: {', '.join(unknown_skills)}")
    return prompts, labels, skills


def build_environment(names: list[str]) -> dict[str, str]:
    if len(names) != len(set(names)):
        raise DataError("--pass-env names must be unique")
    invalid = sorted({name for name in names if not ENV_NAME.fullmatch(name)})
    if invalid:
        raise DataError(f"invalid --pass-env name(s): {', '.join(invalid)}")
    missing = sorted(name for name in names if name not in os.environ)
    if missing:
        raise DataError(f"requested environment variable(s) are not set: {', '.join(missing)}")
    environment = {name: os.environ[name] for name in SAFE_BASE_ENV if name in os.environ}
    environment.update({name: os.environ[name] for name in names})
    environment["PYTHONIOENCODING"] = "utf-8"
    return environment


def valid_usage(value: Any) -> dict[str, int] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        return None
    clean: dict[str, int] = {}
    for key in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"):
        item = value.get(key)
        if item is None:
            continue
        if isinstance(item, bool) or not isinstance(item, int) or item < 0:
            return None
        clean[key] = item
    return clean or None


def validate_predictions(
    response: Any, prompts: list[dict[str, str]], skills: list[str]
) -> tuple[list[dict[str, str]] | None, dict[str, int] | None, str | None]:
    if not isinstance(response, dict) or set(response) - {"predictions", "usage"}:
        return None, None, "adapter_response_invalid"
    predictions = response.get("predictions")
    if not isinstance(predictions, list) or len(predictions) != len(prompts):
        return None, None, "prediction_count_mismatch"
    expected_ids = {item["id"] for item in prompts}
    clean: list[dict[str, str]] = []
    seen: set[str] = set()
    for prediction in predictions:
        if not isinstance(prediction, dict) or set(prediction) != {"id", "selected_skill"}:
            return None, None, "prediction_schema_invalid"
        case_id = prediction["id"]
        selected = prediction["selected_skill"]
        if not isinstance(case_id, str) or case_id not in expected_ids or case_id in seen:
            return None, None, "prediction_ids_invalid"
        if not isinstance(selected, str) or selected not in skills:
            return None, None, "prediction_skill_invalid"
        seen.add(case_id)
        clean.append({"id": case_id, "selected_skill": selected})
    if seen != expected_ids:
        return None, None, "prediction_ids_incomplete"
    usage = valid_usage(response.get("usage"))
    if response.get("usage") is not None and usage is None:
        return None, None, "usage_invalid"
    return clean, usage, None


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(records: list[dict[str, Any]], failures: list[dict[str, Any]], prompts: list[dict[str, str]], labels: dict[str, str], repetitions: int, usage_rows: list[dict[str, int]]) -> dict[str, Any]:
    skill_records: dict[str, list[dict[str, Any]]] = {skill: [] for skill in sorted(set(labels.values()))}
    for record in records:
        skill_records[record["expected_skill"]].append(record)
    by_skill: dict[str, dict[str, int | float]] = {}
    for skill, skill_rows in skill_records.items():
        execution_count = len(skill_rows)
        correct_count = sum(bool(record["correct"]) for record in skill_rows)
        by_skill[skill] = {
            "unique_cases": len({record["id"] for record in skill_rows}),
            "executions": execution_count,
            "correct_executions": correct_count,
            "accuracy": round(correct_count / execution_count, 4) if execution_count else 0.0,
        }

    expected_runs = len(prompts) * repetitions
    correct = sum(bool(record["correct"]) for record in records)
    grouped: dict[str, list[str]] = {}
    for record in records:
        grouped.setdefault(record["id"], []).append(record["selected_skill"])
    fully_repeated = [routes for routes in grouped.values() if len(routes) == repetitions]
    unanimous = sum(len(set(routes)) == 1 for routes in fully_repeated)
    totals = {key: sum(row.get(key, 0) for row in usage_rows) for key in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")}
    mismatch_rows = [
        {"id": record["id"], "repetition": record["repetition"], "expected_skill": record["expected_skill"], "selected_skill": record["selected_skill"]}
        for record in records if not record["correct"]
    ]
    return {
        "status": "COMPLETE" if len(records) == expected_runs and not failures else "INCOMPLETE",
        "case_count": len(prompts),
        "repetitions": repetitions,
        "expected_executions": expected_runs,
        "completed_executions": len(records),
        "incomplete_executions": len(failures),
        "correct": correct,
        "accuracy": round(correct / len(records), 4) if records else None,
        "per_expected_skill": by_skill,
        "mismatches": mismatch_rows,
        "case_route_unanimity": {"cases_with_all_repetitions": len(fully_repeated), "unanimous_cases": unanimous, "fraction": round(unanimous / len(fully_repeated), 4) if fully_repeated else None},
        "usage": totals if usage_rows else None,
        "limits": ["Curated holdout is not a probability sample.", "Repeated prompts are not independent cases.", "Routing accuracy does not measure skill execution quality."],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter-executable", required=True, help="Executable implementing the JSON stdin/stdout routing adapter contract.")
    parser.add_argument("--adapter-arg", action="append", default=[], help="One adapter argument; repeat as needed. No shell is used.")
    parser.add_argument("--run-dir", required=True, type=Path, help="New output directory; existing directories are never overwritten.")
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--timeout-seconds", type=float, default=180.0)
    parser.add_argument("--pass-env", action="append", default=[], metavar="NAME", help="Explicit environment variable forwarded to the adapter.")
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> int:
    if args.repetitions < 1 or args.repetitions > 20:
        raise DataError("--repetitions must be between 1 and 20")
    if not math.isfinite(args.timeout_seconds) or args.timeout_seconds <= 0:
        raise DataError("--timeout-seconds must be greater than 0")
    prompts, labels, skills = load_holdout()
    environment = build_environment(args.pass_env)
    output_dir = args.run_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=False)
    run_id = f"routing-holdout-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    manifest = {
        "schema_version": "1.0",
        "run_id": run_id,
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "dataset": HOLDOUT.name,
        "order": "Random(repetition).shuffle on file order",
        "prompt_count": len(prompts),
        "repetitions": args.repetitions,
        "prompt_set_sha256": sha256(PROMPTS_PATH),
        "label_set_sha256": sha256(LABELS_PATH),
        "adapter_name": Path(args.adapter_arg[0]).name if args.adapter_arg else Path(args.adapter_executable).name,
        "model_id": os.environ.get("SKILL_ROUTER_MODEL_ID"),
        "host_version": os.environ.get("SKILL_ROUTER_HOST_VERSION"),
        "privacy": "synthetic_prompts_only",
        "isolation": "adapter receives no expected labels; process cwd is a fresh temporary directory; environment is allowlisted",
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    results_path = output_dir / "results.jsonl"
    failures_path = output_dir / "failures.jsonl"
    results_path.touch()
    records: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    usage_rows: list[dict[str, int]] = []
    command = [args.adapter_executable, *args.adapter_arg]

    for repetition in range(1, args.repetitions + 1):
        ordered = prompts.copy()
        random.Random(repetition).shuffle(ordered)
        request = {
            "protocol_version": "1.0",
            "run_id": run_id,
            "repetition": repetition,
            "timeout_seconds": max(1, int(args.timeout_seconds) - 5),
            "skill_names": skills,
            "cases": ordered,
        }
        failure: str | None = None
        response: Any = None
        started = time.monotonic()
        try:
            with tempfile.TemporaryDirectory(prefix="skill-routing-holdout-") as workspace:
                completed = subprocess.run(
                    command,
                    input=json.dumps(request, ensure_ascii=False) + "\n",
                    text=True,
                    encoding="utf-8",
                    capture_output=True,
                    timeout=args.timeout_seconds,
                    env=environment,
                    cwd=workspace,
                    shell=False,
                    check=False,
                )
            if len(completed.stdout) > 1_000_000:
                failure = "adapter_output_too_large"
            elif completed.returncode != 0:
                failure = "adapter_exit_nonzero"
            else:
                try:
                    response = json.loads(completed.stdout)
                except json.JSONDecodeError:
                    failure = "adapter_invalid_json"
        except subprocess.TimeoutExpired:
            failure = "adapter_timeout"
        except OSError:
            failure = "adapter_launch_failed"
        elapsed_ms = round((time.monotonic() - started) * 1000, 3)
        if failure is None:
            predictions, usage, failure = validate_predictions(response, prompts, skills)
        else:
            predictions, usage = None, None
        if failure:
            item = {"repetition": repetition, "reason": failure}
            failures.append(item)
            append_jsonl(failures_path, item)
            print(f"INCOMPLETE repetition {repetition}: {failure}", file=sys.stderr)
            continue
        assert predictions is not None
        if usage is not None:
            usage_rows.append(usage)
        for prediction in predictions:
            record = {
                "id": prediction["id"],
                "repetition": repetition,
                "expected_skill": labels[prediction["id"]],
                "selected_skill": prediction["selected_skill"],
                "correct": prediction["selected_skill"] == labels[prediction["id"]],
                "adapter_elapsed_ms": elapsed_ms,
            }
            records.append(record)
            append_jsonl(results_path, record)

    summary = summarize(records, failures, prompts, labels, args.repetitions, usage_rows)
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["status"] == "COMPLETE" else 2


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        return run(args)
    except (DataError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
