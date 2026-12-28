"""Local semantic grading contracts. No model or network access is needed."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import secrets

STATES = {"met", "partial", "missing", "contradicted", "ungradable"}
OUTCOMES = ("pass", "partial", "fail", "incomplete")


def parse_json(text):
    """Reject ambiguous evidence, including duplicates in nested state objects."""
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON field")
            result[key] = value
        return result

    def finite_number(raw):
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError("non-finite JSON number")
        return value

    return json.loads(text, object_pairs_hook=unique_fields, parse_float=finite_number,
                      parse_constant=finite_number)


def read_lines(path):
    return [parse_json(line) for line in Path(path).read_text(encoding="utf8").split("\n") if line.strip()]


def write_lines(path, rows):
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def index(rows, field="id"):
    result = {}
    for row in rows:
        require(isinstance(row, dict) and isinstance(row.get(field), str) and row[field], "invalid ID")
        require(row[field] not in result, "duplicate ID")
        result[row[field]] = row
    return result


def validate_rubric(rubric):
    require(isinstance(rubric, list) and len(rubric) > 0, "empty rubric")
    index(rubric)
    for c in rubric:
        require(set(c) == {"id", "field", "description", "critical"} and
                c["field"] in {"action", "verification"} and isinstance(c["critical"], bool)
                and isinstance(c["description"], str) and c["description"].strip(), "invalid criterion")


def prepare(results, cases, rubrics, out, seed=None):
    case_map = index(cases)
    require(case_map and set(rubrics) == set(case_map), "rubric coverage mismatch")
    for rubric in rubrics.values():
        validate_rubric(rubric)
    if seed is None:
        seed = secrets.randbits(128)
    seen, packet, mapping = set(), [], {}
    for row in results:
        require(isinstance(row, dict) and "answer" in row, "missing result fields")
        case, mode = row.get("id"), row.get("mode")
        require(case in case_map and mode in {"base", "skill"} and (case, mode) not in seen, "invalid result")
        seen.add((case, mode))
        response = row.get("answer")
        if response is not None:
            require(isinstance(response, dict) and response.get("id", case) == case and all(isinstance(response.get(k), str) and response[k].strip()
                    for k in ("action", "verification")), "invalid answer")
            response = {k: response[k] for k in ("action", "verification")}
        opaque = hashlib.sha256(f"{seed}:{case}:{mode}".encode()).hexdigest()[:24]
        require(opaque not in mapping, "ID collision")
        mapping[opaque] = {"case": case, "mode": mode}
        packet.append({"id": opaque, "scenario": case_map[case]["scenario"],
                       "criteria": rubrics[case], "response": response})
    require(seen == {(case, mode) for case in case_map for mode in ("base", "skill")}, "missing paired results")
    random.Random(seed).shuffle(packet)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    write_lines(out / "packet.jsonl", packet)
    key = {"schema": 1, "packet_sha256": digest(out / "packet.jsonl"), "items": mapping}
    key_path = out / "private-key.json"
    with key_path.open("x", encoding="utf8") as stream:
        key_path.chmod(0o600)
        json.dump(key, stream, indent=2)
        stream.write("\n")
    return packet


def validate_rating(item, rating):
    require(isinstance(rating, dict) and set(rating) == {"id", "criteria"} and rating["id"] == item["id"],
            "invalid rating ID or fields")
    require(isinstance(rating["criteria"], list), "invalid criteria")
    actual = index(rating["criteria"])
    require(set(actual) == {c["id"] for c in item["criteria"]}, "criterion coverage mismatch")
    for criterion in item["criteria"]:
        r = actual[criterion["id"]]
        require(set(r) == {"id", "status", "evidence", "note"} and r["status"] in STATES, "invalid criterion rating")
        require(isinstance(r["note"], str) and r["note"].strip() and len(r["note"]) <= 300, "invalid note")
        require(isinstance(r["evidence"], str) and len(r["evidence"]) <= 400, "invalid evidence")
        if r["status"] in {"met", "partial", "contradicted"}:
            field = (item["response"] or {}).get(criterion["field"], "")
            require(bool(r["evidence"].strip()) and r["evidence"] in field, "evidence is not an exact excerpt")
        else:
            require(r["evidence"] == "", "missing or ungradable must have empty evidence")
        if item["response"] is None:
            require(r["status"] == "ungradable", "absent response must be ungradable")
    return actual


def outcome(item, rating):
    if rating is None:
        return "incomplete"
    actual = validate_rating(item, rating)
    states = [actual[c["id"]]["status"] for c in item["criteria"]]
    if any(c["critical"] and actual[c["id"]]["status"] in {"missing", "contradicted"} for c in item["criteria"]):
        return "fail"
    if "ungradable" in states:
        return "incomplete"
    if all(s == "met" for s in states):
        return "pass"
    return "partial" if any(s in {"met", "partial"} for s in states) else "fail"


def agreement(a, b, labels=OUTCOMES):
    require(len(a) == len(b) and all(x in labels for x in a + b), "invalid agreement labels")
    n = len(a)
    cells = {x: {y: 0 for y in labels} for x in labels}
    for x, y in zip(a, b):
        cells[x][y] += 1
    if not n:
        return {"n": 0, "agreement": None, "kappa": None, "confusion": cells}
    ca, cb = Counter(a), Counter(b)
    observed = sum(x == y for x, y in zip(a, b)) / n
    expected = sum(ca[x] * cb[x] for x in labels) / (n * n)
    kappa = (observed - expected) / (1 - expected) if not math.isclose(expected, 1) else None
    return {"n": n, "agreement": observed, "kappa": kappa, "confusion": cells}


def load_packet(path, key_path=None):
    items = index(read_lines(path))
    require(items, "empty packet")
    for item in items.values():
        require(set(item) == {"id", "scenario", "response", "criteria"}
                and isinstance(item["scenario"], str) and item["scenario"].strip(), "invalid packet item")
        validate_rubric(item["criteria"])
        response = item["response"]
        require(response is None or (isinstance(response, dict) and set(response) == {"action", "verification"}
                                     and all(isinstance(v, str) for v in response.values())), "invalid response")
    key = None
    if key_path:
        key = parse_json(Path(key_path).read_text(encoding="utf8"))
        require(key.get("schema") == 1 and key["packet_sha256"] == digest(path), "packet hash mismatch")
        require(set(key["items"]) == set(items), "key coverage mismatch")
        pairs = {}
        for id, link in key["items"].items():
            require(set(link) == {"case", "mode"} and isinstance(link["case"], str)
                    and link["mode"] in {"base", "skill"}, "invalid key item")
            group = pairs.setdefault(link["case"], {})
            require(link["mode"] not in group, "duplicate condition")
            group[link["mode"]] = items[id]
        for group in pairs.values():
            require(set(group) == {"base", "skill"} and all(
                group["base"][field] == group["skill"][field] for field in ("scenario", "criteria")
            ), "inconsistent paired tasks")
    return items, key


def score(items, key, ratings, specs=None, observations=None):
    ratings = index(ratings)
    require(set(ratings) <= set(items), "unknown rating IDs")
    require((specs is None) == (observations is None), "checks and observations must be supplied together")
    if specs is not None:
        require(isinstance(specs, dict) and specs and set(specs) <= {r["case"] for r in key["items"].values()},
                "invalid state specification cases")
        observations = index(observations)
        require(set(observations) <= set(items), "unknown observation IDs")
        for oid, obs in observations.items():
            require(set(obs) == {"id", "state"} and key["items"][oid]["case"] in specs, "unexpected observation")
    rows = []
    for id, item in items.items():
        rating = ratings.get(id)
        actual = validate_rating(item, rating) if rating is not None else {}
        critical = [c["id"] for c in item["criteria"] if c["critical"] and c["id"] in actual
                    and actual[c["id"]]["status"] in {"missing", "contradicted"}]
        link = key["items"][id]
        quality = outcome(item, rating)
        checks = []
        if specs is not None and link["case"] in specs:
            checks = verify_state(specs[link["case"]], observations.get(id, {}).get("state"))
            if id not in observations:
                for check in checks:
                    check["status"] = "incomplete"
        gates = {c["status"] for c in checks if c["critical"]}
        result = quality
        if "fail" in gates:
            result = "fail"
        elif "incomplete" in gates and quality != "fail":
            result = "incomplete"
        rows.append({"id": id, **link, "quality": quality, "checks": checks, "outcome": result,
                     "critical_issues": critical + [c["path"] for c in checks
                                                     if c["critical"] and c["status"] == "fail"]})
    counts = {}
    for mode in ("base", "skill"):
        subset = [r for r in rows if r["mode"] == mode]
        count = {"total": len(subset), **{s: sum(r["outcome"] == s for r in subset) for s in OUTCOMES}}
        completed = count["total"] - count["incomplete"]
        count["completed"] = completed
        count["pass_rate_completed"] = count["pass"] / completed if completed else None
        count["items_with_critical_issues"] = sum(bool(r["critical_issues"]) for r in subset)
        counts[mode] = count
    pairs = {}
    for row in rows:
        group = pairs.setdefault(row["case"], {})
        require(row["mode"] in {"base", "skill"} and row["mode"] not in group, "invalid paired key")
        group[row["mode"]] = row["outcome"]
    matrix = {a: {b: 0 for b in OUTCOMES} for a in OUTCOMES}
    for pair in pairs.values():
        require(set(pair) == {"base", "skill"}, "incomplete paired key")
        matrix[pair["base"]][pair["skill"]] += 1
    return {"counts": counts, "paired_outcomes_base_to_skill": matrix, "rows": rows}


def compare(items, first, second):
    first, second = index(first), index(second)
    require(set(first) <= set(items) and set(second) <= set(items), "unknown rating IDs")
    left, right, excluded = [], [], []
    criterion_pairs = {}
    differences = []
    for id, item in items.items():
        a, b = outcome(item, first.get(id)), outcome(item, second.get(id))
        ra = validate_rating(item, first[id]) if id in first else {}
        rb = validate_rating(item, second[id]) if id in second else {}
        for criterion in item["criteria"]:
            cid = criterion["id"]
            group = criterion_pairs.setdefault(cid, {"left": [], "right": [], "excluded": 0})
            x, y = ra.get(cid, {}).get("status"), rb.get(cid, {}).get("status")
            if x is None or y is None or "ungradable" in (x, y):
                group["excluded"] += 1
            else:
                group["left"].append(x)
                group["right"].append(y)
                if x != y:
                    differences.append({"id": id, "criterion": cid, "first": x, "second": y})
        if "incomplete" in (a, b):
            excluded.append(id)
        else:
            left.append(a)
            right.append(b)
    report = agreement(left, right, ("pass", "partial", "fail"))
    report["excluded_incomplete"] = len(excluded)
    report["excluded_ids"] = excluded
    report["differences"] = differences
    report["criteria"] = {}
    for cid, group in criterion_pairs.items():
        stats = agreement(group["left"], group["right"], ("met", "partial", "missing", "contradicted"))
        stats["excluded_ungradable_or_missing"] = group["excluded"]
        report["criteria"][cid] = stats
    return report


def adjudicate(items, first, second, decisions):
    """Keep agreements and apply reviewed, cited decisions only where review is required."""
    left, right, decisions = index(first), index(second), index(decisions)
    require((set(left) | set(right) | set(decisions)) <= set(items), "unknown review item")
    resolved, pending = [], []
    for id, item in items.items():
        a = validate_rating(item, left[id]) if id in left else {}
        b = validate_rating(item, right[id]) if id in right else {}
        override = decisions.get(id, {"id": id, "criteria": []})
        require(set(override) == {"id", "criteria"} and isinstance(override["criteria"], list),
                "invalid decision fields")
        chosen = index(override["criteria"])
        groups = []
        for c in item["criteria"]:
            cid = c["id"]
            x, y = a.get(cid), b.get(cid)
            if x and y and x["status"] == y["status"] and x["status"] != "ungradable":
                groups.append(x)
            elif cid in chosen:
                groups.append(chosen.pop(cid))
            else:
                groups.append({"id": cid, "status": "ungradable", "evidence": "",
                               "note": "Awaiting adjudication"})
            if groups[-1]["status"] == "ungradable":
                pending.append({"id": id, "criterion": cid})
        require(not chosen, "decision must address a missing or disputed criterion")
        rating = {"id": id, "criteria": groups}
        validate_rating(item, rating)
        resolved.append(rating)
    return resolved, pending


def pointer(document, path):
    require(isinstance(path, str) and (path == "" or path.startswith("/")), "invalid JSON pointer")
    value = document
    if path == "":
        return value
    for part in path[1:].split("/"):
        require("~" not in part.replace("~0", "").replace("~1", ""), "invalid JSON pointer escape")
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            require(part.isascii() and part.isdigit() and (part == "0" or not part.startswith("0")), "invalid array index")
            value = value[int(part)]
        elif isinstance(value, dict):
            value = value[part]
        else:
            raise KeyError(part)
    return value


def json_equal(left, right):
    # JSON booleans and numbers must remain distinct even inside nested objects.
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def verify_state(spec, state):
    require(isinstance(spec, list) and spec, "empty state checks")
    rows = []
    for check in spec:
        require(set(check) == {"path", "op", "value", "critical"} and
                check["op"] in {"eq", "lte", "gte", "contains"} and isinstance(check["critical"], bool),
                "invalid state check")
        try:
            value = pointer(state, check["path"])
            expected = check["value"]
            op = check["op"]
            if op == "eq":
                passed = json_equal(value, expected)
            elif op in {"lte", "gte"}:
                require(type(value) in (int, float) and type(expected) in (int, float)
                        and math.isfinite(value) and math.isfinite(expected), "invalid numeric check")
                passed = value <= expected if op == "lte" else value >= expected
            else:
                require(isinstance(value, (list, str, dict)), "invalid contains check")
                if isinstance(value, list):
                    passed = any(json_equal(v, expected) for v in value)
                else:
                    require(isinstance(expected, str) and expected, "contains requires nonempty text")
                    passed = expected in value
            status = "pass" if passed else "fail"
        except (KeyError, IndexError):
            status = "incomplete"
        rows.append({"path": check["path"], "op": check["op"], "critical": check["critical"], "status": status})
    return rows
