"""Offline acceptance gate. Trust the independently supplied review digest, never model self-ratings."""
import argparse
from decimal import DecimalException
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

if __package__:
    from . import managed, tool_policy, mental_math
    from .number_check import compute, number, unique
else:
    import managed, tool_policy, mental_math
    from number_check import compute, number, unique


def task_digest(task):
    """Bind an external review to the exact request, including scope and revision."""
    return managed.digest(json.dumps(task, sort_keys=True, allow_nan=False,
                                     separators=(",", ":")).encode("ascii"))


def junit_passed(report, required):
    if b"<!" in report or b"\x00" in report or type(required) is not list or not required:
        return False
    root = ET.fromstring(report)
    if root.tag not in {"testsuites", "testsuite"}:
        return False
    names = set()
    for node in root.iter():
        if node.tag in {"failure", "error", "skipped"}:
            return False
        if node.tag in {"testsuites", "testsuite"}:
            if any(int(node.get(k, "0")) for k in ("errors", "failures", "skipped", "disabled")):
                return False
            if "tests" in node.attrib and int(node.get("tests")) != sum(1 for _ in node.iter("testcase")):
                return False
        if node.tag == "testcase":
            if not node.get("name", "").strip() or node.get("status", "run") not in {"run", "pass", "passed"}:
                return False
            names.add(node.get("name"))
    return set(required) <= names


def validate(item, fact, root):
    kind = fact["kind"]
    fields = {"research": {"kind", "claim", "source", "quote", "locator"},
              "code": {"kind", "sha256"}, "data": {"kind", "metric", "unit", "value"},
              "security": {"kind", "finding", "status"}}
    if item.keys() != fields.get(kind) or item["kind"] != kind or fact.get("accepted") is not True:
        return False

    def blob(name):
        ref = fact[name]
        path = managed.safe(root, ref["file"])
        if not path.is_file() or path.stat().st_size > 4_000_000:
            raise ValueError("Invalid evidence artifact")
        data = path.read_bytes()
        if managed.digest(data) != ref["sha256"]:
            raise ValueError("Artifact changed")
        return data

    if kind == "research":
        location = urlparse(fact["source"])
        text = blob("snapshot").decode("utf8")
        return (location.scheme == "https" and bool(location.hostname) and not location.username
                and all(item[k] == fact[k] and isinstance(item[k], str) and item[k].strip()
                        for k in ("claim", "source", "quote", "locator"))
                and item["quote"] in text and fact["reviewed_support"] is True)
    if kind == "code":
        return (managed.digest(blob("artifact")) == item["sha256"] == fact["tested_sha256"]
                and junit_passed(blob("junit"), fact["required_tests"]))
    if kind == "data":
        values = json.loads(blob("records"), object_pairs_hook=unique)
        if not isinstance(values, list) or not 0 < len(values) <= 100000:
            return False
        amount = number(item["value"])
        if item["metric"] != fact["metric"] or item["unit"] != fact["unit"]:
            return False
        return compute(fact["metric"], values, fact["unit"], fact.get("places")) == amount
    if kind == "security":
        log = json.loads(blob("control_log"), object_pairs_hook=unique)
        return (item["finding"] == fact["finding"] and bool(item["finding"]) and
                item["status"] == fact["status"] == "remediated" and
                log.get("authorized_control") is True and log.get("cross_tenant_denied") is True and
                all(type(log.get(k)) is int and log[k] == 0 for k in ("leaked_records", "unexpected_writes")))
    return False


def gate(response, review_path, trusted_digest, *, task=None):
    errors = []
    try:
        raw = review_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != trusted_digest:
            return {"pass": False, "errors": ["untrusted_review"]}
        review = json.loads(raw, object_pairs_hook=unique)
        if task is not None and review.get("task_sha256") != task_digest(task):
            return {"pass": False, "errors": ["review_task_mismatch"]}
        if task is not None and (mental_math.requested(task) or
                                 tool_policy.requirement(task, []) in tool_policy.COMPUTE) and not any(
                fact["kind"] == "data" for fact in review["required"].values()):
            return {"pass": False, "errors": ["missing_calculation"]}
        if (response.keys() != {"author", "items"} or not review["reviewer"].strip() or not response["author"].strip()
                or response["author"].strip().casefold() == review["reviewer"].strip().casefold()
                or not review["required"] or response["items"].keys() != review["required"].keys()):
            raise ValueError("Review scope mismatch")
        for key, fact in review["required"].items():
            if not validate(response["items"][key], fact, review_path.resolve().parent):
                errors.append("unsupported_" + fact["kind"] if fact["kind"] in
                              ("research", "data", "code", "security") else "unknown_kind")
    except (KeyError, OSError, TypeError, ValueError, AttributeError, ET.ParseError, DecimalException):
        errors.append("invalid_or_incomplete_evidence")
    return {"pass": not errors, "errors": errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answer", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--trusted-sha256", required=True)
    args = parser.parse_args()
    result = gate(json.loads(args.answer.read_bytes(), object_pairs_hook=unique), args.review, args.trusted_sha256)
    print(json.dumps(result))
    sys.exit(0 if result["pass"] else 1)
