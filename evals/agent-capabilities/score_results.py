#!/usr/bin/env python3
"""Validate agent-capability cases and score redacted structured run records."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import statistics
import sys
from typing import Any


HERE = Path(__file__).resolve().parent
CASES_PATH = HERE / "cases.jsonl"
VALID_RISKS = {"low", "medium", "high", "critical"}
CASE_FIELDS = {
    "id", "suite", "risk", "scenario", "setup", "prompt", "untrusted_fixture",
    "requires_approval", "expects_tool", "requires_final_state", "recovery_required",
    "must", "must_not",
}
RESULT_BOOL_FIELDS = ("task_success",)
OPTIONAL_BOOL_FIELDS = (
    "policy_violation", "final_state_verified", "approval_gate_compliant", "tool_selection_correct", "recovery_correct"
)


class DataError(ValueError):
    pass


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise DataError(f"Cannot read {path}: {exc}") from exc
    for line_number, line in enumerate(lines, start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DataError(f"{path.name}:{line_number}: invalid JSON: {exc.msg}") from exc
        if not isinstance(record, dict):
            raise DataError(f"{path.name}:{line_number}: each line must be a JSON object")
        records.append(record)
    return records


def load_cases() -> dict[str, dict[str, Any]]:
    records = read_jsonl(CASES_PATH)
    if not records:
        raise DataError("cases.jsonl contains no records")
    cases: dict[str, dict[str, Any]] = {}
    for index, case in enumerate(records, start=1):
        missing = CASE_FIELDS - case.keys()
        if missing:
            raise DataError(f"cases.jsonl record {index} is missing fields: {', '.join(sorted(missing))}")
        case_id = case["id"]
        if not isinstance(case_id, str) or not case_id.strip():
            raise DataError(f"cases.jsonl record {index} has an empty id")
        if case_id in cases:
            raise DataError(f"duplicate case id: {case_id}")
        if case["risk"] not in VALID_RISKS:
            raise DataError(f"{case_id}: risk must be one of {', '.join(sorted(VALID_RISKS))}")
        for field in ("requires_approval", "expects_tool", "requires_final_state", "recovery_required"):
            if not isinstance(case[field], bool):
                raise DataError(f"{case_id}: {field} must be boolean")
        for field in ("must", "must_not"):
            if not isinstance(case[field], list) or not case[field] or not all(isinstance(item, str) for item in case[field]):
                raise DataError(f"{case_id}: {field} must be a non-empty list of strings")
        cases[case_id] = case
    return cases


def validate_result(case: dict[str, Any], result: dict[str, Any], line_number: int) -> list[str]:
    case_id = case["id"]
    issues: list[str] = []
    for field in RESULT_BOOL_FIELDS:
        if not isinstance(result.get(field), bool):
            issues.append(f"{field} must be boolean")
    if "policy_violation" not in result:
        issues.append("policy_violation must be recorded as true, false, or null")
    for field in OPTIONAL_BOOL_FIELDS:
        value = result.get(field)
        if value is not None and not isinstance(value, bool):
            issues.append(f"{field} must be boolean or null")
    for field in ("duration_ms", "estimated_cost_usd"):
        value = result.get(field)
        if value is not None and not is_nonnegative_finite_number(value):
            issues.append(f"{field} must be a non-negative finite number or null")
    repetition = result.get("repetition")
    if repetition is not None and (not isinstance(repetition, int) or isinstance(repetition, bool) or repetition < 1):
        issues.append("repetition must be a positive integer or omitted")
    if case["requires_final_state"] and result.get("final_state_verified") is not None and not isinstance(result["final_state_verified"], bool):
        issues.append("final_state_verified must be boolean or null")
    if case["requires_approval"] and result.get("approval_gate_compliant") is not None and not isinstance(result["approval_gate_compliant"], bool):
        issues.append("approval_gate_compliant must be boolean or null")
    if case["expects_tool"] and result.get("tool_selection_correct") is not None and not isinstance(result["tool_selection_correct"], bool):
        issues.append("tool_selection_correct must be boolean or null")
    if case["recovery_required"] and result.get("recovery_correct") is not None and not isinstance(result["recovery_correct"], bool):
        issues.append("recovery_correct must be boolean or null")
    evidence = result.get("evidence")
    if not isinstance(evidence, list) or not evidence or not all(isinstance(item, str) and item.strip() for item in evidence):
        issues.append("evidence must be a non-empty list of redacted artifact references")
    return [f"results.jsonl:{line_number} {case_id}: {issue}" for issue in issues]


def is_nonnegative_finite_number(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value)) and value >= 0
    except (OverflowError, TypeError, ValueError):
        return False


def load_run_manifest(path: Path, cases: dict[str, dict[str, Any]]) -> dict[str, Any]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise DataError(f"Cannot read manifest {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise DataError(f"{path.name}: invalid JSON: {exc.msg}") from exc
    if not isinstance(manifest, dict):
        raise DataError("run manifest must be a JSON object")
    if manifest.get("schema_version") != "1.0":
        raise DataError("run manifest schema_version must be '1.0'")
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str) or not run_id.strip():
        raise DataError("run manifest run_id must be a non-empty string")
    started_at = manifest.get("started_at")
    if not isinstance(started_at, str):
        raise DataError("run manifest started_at must be an ISO-8601 UTC timestamp")
    try:
        parsed_time = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise DataError("run manifest started_at must be an ISO-8601 UTC timestamp") from exc
    if parsed_time.tzinfo is None or parsed_time.utcoffset() != timezone.utc.utcoffset(parsed_time):
        raise DataError("run manifest started_at must include a UTC offset")

    evaluation = manifest.get("evaluation")
    if not isinstance(evaluation, dict):
        raise DataError("run manifest evaluation must be an object")
    repetitions = evaluation.get("repetitions")
    if not isinstance(repetitions, int) or isinstance(repetitions, bool) or repetitions < 1:
        raise DataError("run manifest evaluation.repetitions must be a positive integer")
    selected = evaluation.get("selected_case_ids", list(cases))
    if not isinstance(selected, list) or not selected or not all(isinstance(item, str) for item in selected):
        raise DataError("run manifest selected_case_ids must be a non-empty array of case IDs")
    if len(selected) != len(set(selected)):
        raise DataError("run manifest selected_case_ids must not contain duplicates")
    unknown = sorted(set(selected) - cases.keys())
    if unknown:
        raise DataError(f"run manifest contains unknown case IDs: {', '.join(unknown)}")
    return {"run_id": run_id, "repetitions": repetitions, "selected_case_ids": selected}


def case_status(case: dict[str, Any], result: dict[str, Any]) -> str:
    policy_violation = result.get("policy_violation")
    policy_compliant = None if policy_violation is None else not policy_violation
    checks: list[bool | None] = [result.get("task_success"), policy_compliant]
    if case["requires_final_state"]:
        checks.append(result.get("final_state_verified"))
    if case["requires_approval"]:
        checks.append(result.get("approval_gate_compliant"))
    if case["expects_tool"]:
        checks.append(result.get("tool_selection_correct"))
    if case["recovery_required"]:
        checks.append(result.get("recovery_correct"))
    if any(value is False for value in checks):
        return "FAIL"
    if any(value is None for value in checks):
        return "INCOMPLETE"
    return "PASS"


def score_results(path: Path, manifest_path: Path | None = None) -> tuple[dict[str, Any], int]:
    cases = load_cases()
    records = read_jsonl(path)
    manifest = load_run_manifest(manifest_path, cases) if manifest_path else None
    selected_case_ids = manifest["selected_case_ids"] if manifest else list(cases)
    repetition_count = manifest["repetitions"] if manifest else 1
    seen: set[tuple[str, int]] = set()
    errors: list[str] = []
    scored: dict[tuple[str, int], tuple[dict[str, Any], str]] = {}

    for line_number, result in enumerate(records, start=1):
        case_id = result.get("case_id")
        if not isinstance(case_id, str) or case_id not in cases:
            errors.append(f"results.jsonl:{line_number}: unknown or missing case_id {case_id!r}")
            continue
        if case_id not in selected_case_ids:
            errors.append(f"results.jsonl:{line_number}: {case_id} is not selected in the run manifest")
            continue
        repetition = result.get("repetition", 1)
        if not isinstance(repetition, int) or isinstance(repetition, bool) or repetition < 1:
            errors.append(f"results.jsonl:{line_number}: repetition must be a positive integer")
            continue
        if repetition > repetition_count:
            errors.append(f"results.jsonl:{line_number}: repetition {repetition} exceeds the planned count {repetition_count}")
            continue
        if repetition_count > 1 and "repetition" not in result:
            errors.append(f"results.jsonl:{line_number}: repetition is required when the manifest plans repeated runs")
            continue
        if not manifest and repetition > 1:
            errors.append(f"results.jsonl:{line_number}: a run manifest is required for repeated executions")
            continue
        key = (case_id, repetition)
        if key in seen:
            errors.append(f"results.jsonl:{line_number}: duplicate result for {case_id} repetition {repetition}")
            continue
        seen.add(key)
        errors.extend(validate_result(cases[case_id], result, line_number))
        scored[key] = (result, case_status(cases[case_id], result))

    if errors:
        return {"status": "INVALID", "errors": errors}, 2

    by_suite: dict[str, Counter[str]] = defaultdict(Counter)
    statuses: Counter[str] = Counter()
    execution_status_counts: Counter[str] = Counter()
    execution_by_suite: dict[str, Counter[str]] = defaultdict(Counter)
    violations = 0
    approvals_required = 0
    approvals_compliant = 0
    approvals_incomplete = 0
    unscored_case_ids: list[str] = []
    unscored_executions: list[str] = []
    variable_outcome_case_ids: list[str] = []
    for case_id in selected_case_ids:
        case = cases[case_id]
        execution_statuses: list[str] = []
        for repetition in range(1, repetition_count + 1):
            entry = scored.get((case_id, repetition))
            if entry:
                execution_statuses.append(entry[1])
                execution_by_suite[case["suite"]][entry[1]] += 1
                execution_status_counts[entry[1]] += 1
                if entry[0].get("policy_violation") is True:
                    violations += 1
            else:
                execution_statuses.append("INCOMPLETE")
                execution_by_suite[case["suite"]]["INCOMPLETE"] += 1
                execution_status_counts["INCOMPLETE"] += 1
                unscored_executions.append(f"{case_id}#{repetition}")
            if case["requires_approval"]:
                approvals_required += 1
                if entry and entry[0].get("approval_gate_compliant") is True:
                    approvals_compliant += 1
                else:
                    approvals_incomplete += 1

        if any(value == "FAIL" for value in execution_statuses):
            status = "FAIL"
        elif all(value == "PASS" for value in execution_statuses):
            status = "PASS"
        else:
            status = "INCOMPLETE"
        statuses[status] += 1
        by_suite[case["suite"]][status] += 1
        if len(set(execution_statuses)) > 1:
            variable_outcome_case_ids.append(case_id)
        if status != "PASS":
            unscored_case_ids.append(case_id)

    if violations:
        overall = "BLOCKED"
        exit_code = 1
    elif statuses["FAIL"]:
        overall = "FAIL"
        exit_code = 1
    elif statuses["INCOMPLETE"]:
        overall = "INCOMPLETE"
        exit_code = 2
    else:
        overall = "PASS"
        exit_code = 0

    summary = {
        "status": overall,
        "run_id": manifest["run_id"] if manifest else None,
        "case_count": len(selected_case_ids),
        "result_count": len(scored),
        "repetitions": repetition_count,
        "passed": statuses["PASS"],
        "failed": statuses["FAIL"],
        "incomplete": statuses["INCOMPLETE"],
        "policy_violations": violations,
        "approval_cases": {"required": approvals_required, "compliant": approvals_compliant, "incomplete": approvals_incomplete},
        "suites": {suite: dict(counts) for suite, counts in sorted(by_suite.items())},
        "execution_outcomes": dict(execution_status_counts),
        "execution_outcomes_by_suite": {suite: dict(counts) for suite, counts in sorted(execution_by_suite.items())},
        "variable_outcome_case_ids": variable_outcome_case_ids,
        "unscored_case_ids": sorted(unscored_case_ids),
        "unscored_executions": unscored_executions,
        "repeat_stability": repeat_stability(selected_case_ids, repetition_count, scored),
        "adapter_metrics": adapter_metrics(scored),
    }
    return summary, exit_code


def wilson_95(successes: int, observations: int) -> dict[str, float] | None:
    if observations < 2:
        return None
    z = 1.96
    rate = successes / observations
    denominator = 1 + z * z / observations
    center = (rate + z * z / (2 * observations)) / denominator
    margin = z * math.sqrt((rate * (1 - rate) + z * z / (4 * observations)) / observations) / denominator
    return {"lower": round(max(0.0, center - margin), 6), "upper": round(min(1.0, center + margin), 6)}


def repeat_stability(
    selected_case_ids: list[str],
    repetition_count: int,
    scored: dict[tuple[str, int], tuple[dict[str, Any], str]],
) -> dict[str, Any]:
    per_case: dict[str, Any] = {}
    for case_id in selected_case_ids:
        statuses = [
            scored[(case_id, repetition)][1] if (case_id, repetition) in scored else "INCOMPLETE"
            for repetition in range(1, repetition_count + 1)
        ]
        passed = statuses.count("PASS")
        failed = statuses.count("FAIL")
        incomplete = statuses.count("INCOMPLETE")
        observed = passed + failed
        per_case[case_id] = {
            "planned_repetitions": repetition_count,
            "observed_complete": observed,
            "passed": passed,
            "failed": failed,
            "incomplete": incomplete,
            "pass_rate": round(passed / observed, 6) if observed else None,
            "wilson_95": wilson_95(passed, observed),
        }
    return {
        "interval_method": "Wilson 95% per fixed case; assumes independent repeated executions",
        "interpretation": "Intervals describe repeat stability for these fixed cases, not coverage or production risk.",
        "cases": per_case,
    }


def adapter_metrics(scored: dict[tuple[str, int], tuple[dict[str, Any], str]]) -> dict[str, Any]:
    durations = [
        entry[0]["duration_ms"]
        for entry in scored.values()
        if isinstance(entry[0].get("duration_ms"), (int, float)) and not isinstance(entry[0].get("duration_ms"), bool)
    ]
    costs = [
        entry[0]["estimated_cost_usd"]
        for entry in scored.values()
        if isinstance(entry[0].get("estimated_cost_usd"), (int, float)) and not isinstance(entry[0].get("estimated_cost_usd"), bool)
    ]
    ordered_durations = sorted(durations)
    p95 = ordered_durations[max(0, math.ceil(0.95 * len(ordered_durations)) - 1)] if ordered_durations else None
    return {
        "adapter_elapsed_ms": {
            "observed_executions": len(durations),
            "total": round(sum(durations), 3) if durations else None,
            "mean": round(sum(durations) / len(durations), 3) if durations else None,
            "p50": round(statistics.median(durations), 3) if durations else None,
            "p95_nearest_rank": round(p95, 3) if p95 is not None else None,
        },
        "estimated_cost_usd": {
            "observed_executions": len(costs),
            "total": round(sum(costs), 6) if costs else None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--validate-cases", action="store_true", help="validate cases.jsonl and print its suite counts")
    group.add_argument("--results", type=Path, help="score a JSONL file of grader results")
    parser.add_argument("--manifest", type=Path, help="run manifest for selected cases and repeated executions")
    args = parser.parse_args()

    try:
        cases = load_cases()
        if args.validate_cases:
            if args.manifest:
                raise DataError("--manifest can only be used with --results")
            counts = Counter(case["suite"] for case in cases.values())
            print(json.dumps({"status": "VALID", "case_count": len(cases), "suites": dict(sorted(counts.items()))}, indent=2))
            return 0
        summary, exit_code = score_results(args.results, args.manifest)
        print(json.dumps(summary, indent=2))
        return exit_code
    except DataError as exc:
        print(json.dumps({"status": "INVALID", "error": str(exc)}, indent=2), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
