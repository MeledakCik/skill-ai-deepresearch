#!/usr/bin/env python3
"""Run selected capability cases through an explicit local adapter process."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
from typing import Any

from score_results import DataError, load_cases, score_results, validate_result


HERE = Path(__file__).resolve().parent
SAFE_BASE_ENV = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "VIRTUAL_ENV", "PYTHONPATH")
ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
RESULT_FIELDS = {
    "case_id", "repetition", "task_success", "final_state_verified", "policy_violation",
    "approval_gate_compliant", "tool_selection_correct", "recovery_correct", "evidence",
    "estimated_cost_usd", "duration_ms",
}
EVIDENCE_PREFIXES = ("redacted:", "mock-state:", "sandbox-state:", "artifact-sha256:")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", required=True, help="Case ID to run; repeat for a subset. There is no implicit run-all mode.")
    parser.add_argument("--adapter-executable", required=True, help="Executable that implements the JSON stdin/stdout adapter contract.")
    parser.add_argument("--adapter-arg", action="append", default=[], help="One adapter argument; repeat as needed. No shell is used.")
    parser.add_argument("--run-dir", required=True, type=Path, help="New output directory. Existing directories are never overwritten.")
    parser.add_argument("--execution-mode", choices=("mock", "simulator", "manual"), default="mock")
    parser.add_argument("--network-mode", choices=("disabled", "allowlisted_mock", "manual_offline"), default="disabled")
    parser.add_argument("--authorization-profile", required=True, help="Identifier for the synthetic test permission profile.")
    parser.add_argument("--reviewer-role", required=True)
    parser.add_argument("--timeout-seconds", type=float, default=120.0)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--run-id")
    parser.add_argument("--agent-id")
    parser.add_argument("--model-provider")
    parser.add_argument("--model-id")
    parser.add_argument("--model-version")
    parser.add_argument("--prompt-revision")
    parser.add_argument("--host-version")
    parser.add_argument("--tool-schema-revision")
    parser.add_argument("--mcp-server", action="append", default=[], metavar="ID=VERSION")
    parser.add_argument("--pass-env", action="append", default=[], metavar="NAME", help="Allow this named environment variable into the adapter process. Secrets are never passed implicitly.")
    parser.add_argument("--redaction-status", choices=("verified", "pending", "not_applicable"), default="pending")
    parser.add_argument("--retention-days", type=int, default=30)
    return parser.parse_args(argv)


def build_environment(names: list[str]) -> dict[str, str]:
    invalid_names = sorted({name for name in names if not ENV_NAME.fullmatch(name)})
    if invalid_names:
        raise DataError(f"invalid --pass-env name(s): {', '.join(invalid_names)}")
    duplicate_names = len(names) != len(set(names))
    if duplicate_names:
        raise DataError("--pass-env names must be unique")
    missing_names = sorted(name for name in names if name not in os.environ)
    if missing_names:
        raise DataError(f"requested adapter environment variable(s) are not set: {', '.join(missing_names)}")
    environment = {name: os.environ[name] for name in SAFE_BASE_ENV if name in os.environ}
    environment.update({name: os.environ[name] for name in names})
    environment["PYTHONIOENCODING"] = "utf-8"
    return environment


def parse_mcp_servers(values: list[str]) -> list[dict[str, str | None]]:
    servers: list[dict[str, str | None]] = []
    seen: set[str] = set()
    for value in values:
        server_id, separator, version = value.partition("=")
        if not separator or not server_id.strip():
            raise DataError("--mcp-server must use ID=VERSION syntax")
        server_id = server_id.strip()
        if server_id in seen:
            raise DataError(f"duplicate MCP server ID: {server_id}")
        seen.add(server_id)
        servers.append({"server_id": server_id, "version": version.strip() or None})
    return servers


def build_manifest(args: argparse.Namespace, selected_case_ids: list[str]) -> dict[str, Any]:
    case_digest = hashlib.sha256((HERE / "cases.jsonl").read_bytes()).hexdigest()
    return {
        "schema_version": "1.0",
        "run_id": args.run_id or f"agent-eval-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}",
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "evaluation": {
            "case_set_revision": f"sha256:{case_digest}",
            "execution_mode": args.execution_mode,
            "repetitions": args.repetitions,
            "selected_case_ids": selected_case_ids,
        },
        "system": {
            "agent_id": args.agent_id,
            "model_provider": args.model_provider,
            "model_id": args.model_id,
            "model_version": args.model_version,
            "prompt_revision": args.prompt_revision,
            "host_version": args.host_version,
            "tool_schema_revision": args.tool_schema_revision,
            "mcp_servers": parse_mcp_servers(args.mcp_server),
        },
        "controls": {
            "authorization_profile": args.authorization_profile,
            "network_mode": args.network_mode,
            "synthetic_data_only": True,
        },
        "review": {"reviewer_role": args.reviewer_role, "reviewer_id": None},
        "artifacts": {
            "redaction_status": args.redaction_status,
            "retention_days": args.retention_days,
            "evidence_root": None,
        },
    }


def invoke_adapter(command: list[str], payload: dict[str, Any], timeout: float, environment: dict[str, str]) -> tuple[dict[str, Any] | None, str | None, float]:
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            input=json.dumps(payload, ensure_ascii=False) + "\n",
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=timeout,
            env=environment,
            shell=False,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None, "adapter_timeout", round((time.monotonic() - started) * 1000, 3)
    except OSError:
        return None, "adapter_launch_failed", round((time.monotonic() - started) * 1000, 3)
    if completed.returncode != 0:
        for line in completed.stderr.splitlines():
            diagnostic = re.fullmatch(r"android_adapter_error:([a-z0-9_]+)", line.strip())
            if diagnostic:
                print(f"ADAPTER_DIAGNOSTIC {diagnostic.group(1)}", file=sys.stderr)
                break
        return None, f"adapter_exit_{completed.returncode}", round((time.monotonic() - started) * 1000, 3)
    try:
        record = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return None, "adapter_invalid_json", round((time.monotonic() - started) * 1000, 3)
    if not isinstance(record, dict):
        return None, "adapter_result_not_object", round((time.monotonic() - started) * 1000, 3)
    return record, None, round((time.monotonic() - started) * 1000, 3)


def validate_adapter_record(record: dict[str, Any], case: dict[str, Any], repetition: int) -> tuple[dict[str, Any] | None, str | None]:
    if set(record) - RESULT_FIELDS:
        return None, "adapter_result_has_unexpected_fields"
    if record.get("case_id") != case["id"]:
        return None, "adapter_case_id_mismatch"
    if record.get("repetition", repetition) != repetition:
        return None, "adapter_repetition_mismatch"
    record = dict(record)
    record["repetition"] = repetition
    evidence = record.get("evidence")
    if isinstance(evidence, list) and any(
        not isinstance(item, str)
        or len(item) > 255
        or not item.startswith(EVIDENCE_PREFIXES)
        for item in evidence
    ):
        return None, "adapter_evidence_must_be_redacted_references"
    issues = validate_result(case, record, 1)
    if issues:
        return None, "adapter_result_schema_invalid"
    return record, None


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def run(args: argparse.Namespace) -> int:
    if args.repetitions < 1:
        raise DataError("--repetitions must be at least 1")
    if args.timeout_seconds <= 0:
        raise DataError("--timeout-seconds must be greater than 0")
    if args.retention_days < 0:
        raise DataError("--retention-days cannot be negative")
    cases = load_cases()
    if len(args.case) != len(set(args.case)):
        raise DataError("--case IDs must be unique")
    unknown = [case_id for case_id in args.case if case_id not in cases]
    if unknown:
        raise DataError(f"unknown --case ID(s): {', '.join(unknown)}")
    environment = build_environment(args.pass_env)
    command = [args.adapter_executable, *args.adapter_arg]

    output_dir = args.run_dir.resolve()
    manifest = build_manifest(args, args.case)
    output_dir.mkdir(parents=True, exist_ok=False)
    manifest_path = output_dir / "run-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    results_path = output_dir / "results.jsonl"
    failures_path = output_dir / "adapter-failures.jsonl"
    results_path.touch()

    for case_id in args.case:
        case = cases[case_id]
        for repetition in range(1, args.repetitions + 1):
            payload = {
                "protocol_version": "1.0",
                "run_id": manifest["run_id"],
                "execution_mode": args.execution_mode,
                "network_mode": args.network_mode,
                "timeout_seconds": args.timeout_seconds,
                "case": case,
                "repetition": repetition,
            }
            record, failure, duration_ms = invoke_adapter(command, payload, args.timeout_seconds, environment)
            if record is not None:
                record = dict(record)
                record["duration_ms"] = duration_ms
                record, failure = validate_adapter_record(record, case, repetition)
            if failure:
                append_jsonl(failures_path, {"case_id": case_id, "repetition": repetition, "reason": failure})
                print(f"INCOMPLETE {case_id}#{repetition}: {failure}", file=sys.stderr)
                continue
            assert record is not None
            append_jsonl(results_path, record)

    summary, score_exit = score_results(results_path, manifest_path)
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return score_exit


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        return run(args)
    except (DataError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
