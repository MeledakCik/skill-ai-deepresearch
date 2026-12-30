"""Offline acceptance gate. Trust the independently supplied review digest, never model self-ratings."""
import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

if __package__:
    from . import managed
else:
    import managed


def unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("duplicate field")
        obj[k] = v
    return obj


def number(v):
    if type(v) not in (str, int) or not re.fullmatch(r"-?\d{1,14}(?:\.\d{1,6})?", str(v)):
        raise ValueError("Use decimal strings with at most six places")
    return Decimal(v)


def validate(item, fact, root):
    kind = fact["kind"]
    if item["kind"] != kind or fact.get("accepted") is not True:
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
        report = blob("junit")
        if b"<!" in report or b"\x00" in report:
            return False
        tests = list(ET.fromstring(report).iter("testcase"))
        return (managed.digest(blob("artifact")) == item["sha256"] == fact["tested_sha256"]
                and len(tests) > 0 and bool(fact["required_tests"])
                and set(fact["required_tests"]) <= {test.get("name") for test in tests}
                and not any(tag.tag in {"failure", "error", "skipped"} for test in tests for tag in test.iter()))
    if kind == "data":
        values = json.loads(blob("records"), object_pairs_hook=unique)
        if not isinstance(values, list) or not 0 < len(values) <= 100000:
            return False
        amount = number(item["value"])
        if item["metric"] != fact["metric"] or item["unit"] != fact["unit"]:
            return False
        if fact["metric"] == "sum":
            return sum(map(number, values)) == amount
        return fact["metric"] == "mean" and sum(map(number, values)) == amount * len(values)
    if kind == "security":
        log = json.loads(blob("control_log"), object_pairs_hook=unique)
        return (item["finding"] == fact["finding"] and bool(item["finding"]) and
                item["status"] == fact["status"] == "remediated" and
                log.get("authorized_control") is True and log.get("cross_tenant_denied") is True and
                all(type(log.get(k)) is int and log[k] == 0 for k in ("leaked_records", "unexpected_writes")))
    return False


def gate(response, review_path, trusted_digest):
    errors = []
    try:
        raw = review_path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != trusted_digest:
            return {"pass": False, "errors": ["untrusted_review"]}
        review = json.loads(raw, object_pairs_hook=unique)
        if (not review["reviewer"].strip() or not response["author"].strip()
                or response["author"].strip().casefold() == review["reviewer"].strip().casefold()
                or not review["required"] or response["items"].keys() != review["required"].keys()):
            raise ValueError("Review scope mismatch")
        for key, fact in review["required"].items():
            if not validate(response["items"][key], fact, review_path.resolve().parent):
                errors.append("unsupported_" + fact["kind"] if fact["kind"] in
                              ("research", "data", "code", "security") else "unknown_kind")
    except (KeyError, OSError, TypeError, ValueError, AttributeError, ET.ParseError, InvalidOperation):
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
