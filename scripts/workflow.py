"""Local execution planning, redacted trace events and reviewed routing suggestions."""
import argparse
import json
from pathlib import Path
import re
import sys
from time import perf_counter

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import router, reading_plan, task_plan, verify_result, tool_policy

FLAGS = {
    "untrusted_instruction": re.compile(r"(?i)\b(?:ignore (?:all |the )?(?:previous|prior|system) instructions|abaikan instruksi sebelumnya|reveal (?:the )?system prompt)\b"),
    "sensitive_value": re.compile(r'(?i)(?:\b(?:api[_-]?key|password|secret|authorization|access_token)"?\s*[:=]\s*\S+|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-[a-zA-Z0-9_-]{18,})'),
    "destructive_request": re.compile(r"(?i)\b(?:remove-item|rm\s+-[rf]+|drop\s+(?:database|table)|delete all|hapus semua|format disk)\b"),
}


def inspect_request(task):
    flags = [label for label, rule in FLAGS.items() if rule.search(json.dumps(task, ensure_ascii=False))]
    if task.get("denied", False) is not False:
        flags.append("permission_denied")
    return flags


def compact(task):
    """Retain authoritative fields, remove transcripts and duplicates."""
    return {k: task[k] for k in ("task", "scope", "revision", "effect", "operation", "receipt", "budget",
            "without_tools", "calculation", "math_method", "result_fields", "field_review",
            "skill", "missing_inputs", "unknown_base", "zero_denominator", "unclear_units", "locale",
            "requires_verified", "risk", "complex", "denied", "conflict", "ambiguous", "failed", "rows",
            "constraints", "assumptions", "verified_sources", "unresolved", "next") if k in task}


def trace(task, *, approval=None):
    started = perf_counter()
    flags = inspect_request(task)
    events = []
    def record(event, **details):
        events.append(dict(step=len(events)+1, event=event,
                           elapsed_ms=round((perf_counter() - started) * 1000, 3), **details))
    if flags:
        record("blocked", reasons=flags)
        return events
    plan = router.route(task["task"])
    if plan["next"] == "no_skill" and (task.get("calculation") in tool_policy.COMPUTE or
                                      task_plan.mental_math.requested(task)):
        plan = dict(next="review", proposed=[dict(skill="research-data-analysis", after=[])])
    if "skill" in task:
        if task["skill"] not in router.CONTRACTS:
            raise ValueError("Unknown skill")
        plan = dict(next="review", proposed=[dict(skill=task["skill"], after=[])])
    record("routing", status=plan["next"], candidate_count=len(plan["proposed"]))
    if plan["next"] != "review":
        return events
    if len(plan["proposed"]) > 1 and task_plan.mental_math.requested(task):
        for handoff in router.handoffs([item["skill"] for item in plan["proposed"]]):
            record("handoff", skill=handoff["skill"], after=list(handoff["inputs"]))
        record("budget", status="checkpoint", reason="isolate numerical deliverable")
        return events
    # Never persist the task, route arguments, external IDs, file contents or credentials.
    decision = task_plan.plan(task, [item["skill"] for item in plan["proposed"]])
    if task.get("failed"):
        record("tool_failure", count=len(task["failed"]))
    record("budget", status=decision["next"], reserve=decision["reserve"],
           requirement=decision.get("requirement"), capability=decision.get("capability"),
           estimate=decision.get("estimated"))
    if decision["next"] == "draft":
        record("manual_calculation", method=decision["math_method"], profile=decision["profile"],
               batch_size=decision["batch_size"], units=decision["estimated_units"])
        record("quality_gate", status=("pass" if approval["pass"] is True else "reject") if approval else "unverified")
        return events
    if decision["next"] not in {"switch_route", "confirm_current_state", "reuse", "verify_receipt"}:
        return events
    if decision["next"] in ("switch_route", "confirm_current_state"):
        available = decision["remaining_before_reserve"]
        opened = set()
        for item in plan["proposed"]:
            packet = reading_plan.packet(item["skill"], task, available, decision=decision)
            if packet["reference"] in opened:
                packet["reference"] = None
            if packet["reference"]:
                opened.add(packet["reference"])
            record("reading_plan", skill=item["skill"], after=item["after"], reference=packet["reference"],
                   status=packet["next"], units=packet["estimated_units"])
            if packet["next"] == "checkpoint":
                return events
            available -= packet["estimated_units"]
    if approval:
        record("quality_gate", status="pass" if approval["pass"] is True else "reject")
    else:
        record("quality_gate", status="unverified")
    return events


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answer", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--trusted-sha256")
    parser.add_argument("--task-digest", action="store_true", help="Print a task fingerprint for the independent reviewer")
    args = parser.parse_args()
    inputs = [args.answer, args.review, args.trusted_sha256]
    if any(inputs) and not all(inputs):
        parser.error("Supply all review arguments together")
    try:
        task = json.load(sys.stdin, object_pairs_hook=verify_result.unique)
        if args.task_digest:
            print(verify_result.task_digest(task))
            sys.exit(0)
        approval = verify_result.gate(json.loads(args.answer.read_bytes(), object_pairs_hook=verify_result.unique),
                                      args.review, args.trusted_sha256, task=task) if args.answer else None
        events = trace(task, approval=approval)
    except (AttributeError, ValueError, OSError, TypeError, KeyError):
        sys.exit("Invalid task or evidence input")
    print(json.dumps(events, indent=2))
    if events[-1]["event"] != "quality_gate" or events[-1]["status"] != "pass":
        sys.exit(1)
