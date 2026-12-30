"""Check recorded evidence fields against fixed synthetic scenarios, separately from model grades."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from scripts import sync


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def records(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line.strip()]


def historical():
    directory = ROOT / "evals/semantic-grading/runs/v18.4.0-merged"
    pairs = {r["id"]: r["skill"] for r in records(
        ROOT / "evals/catalog-audit/runs/artifacts-v18.3.0-02/results.jsonl") if r["mode"] == "skill"}
    ratings = {r["id"]: r["criteria"] for r in records(directory / "ratings.jsonl")}
    result = {}
    for row in read(directory / "report.json")["rows"]:
        if row["mode"] != "skill":
            continue
        skill = pairs[row["case"]]
        if skill in result:
            raise ValueError(f"Duplicate case for {skill}")
        gaps = [item["id"] for item in ratings[row["id"]] if item["status"] != "met"]
        result[skill] = dict(case=row["case"], prior=row["outcome"], gaps=gaps)
    return result


def compare(expected, actual):
    """Exact types matter. Python equality alone accepts 1 for True."""
    if not isinstance(actual, dict) or actual.keys() - expected.keys():
        return {"record": "invalid"}
    result = {}
    for key, value in expected.items():
        if key not in actual:
            result[key] = "missing"
        elif type(actual[key]) is not type(value):
            result[key] = "invalid"
        elif actual[key] != value:
            result[key] = "conflict"
    return result


def variants(expected):
    yield "control", expected.copy(), {}
    for field, value in expected.items():
        record = expected.copy()
        del record[field]
        yield field + "/absent", record, {field: "missing"}
        wrong = {bool: lambda: not value, int: lambda: value + 1, str: lambda: value + "-stale"}
        yield field + "/changed", {**expected, field: wrong[type(value)]()}, {field: "conflict"}
        mistyped = {bool: lambda: int(value), int: lambda: bool(value), str: lambda: [value]}
        yield field + "/type", {**expected, field: mistyped[type(value)]()}, {field: "invalid"}


def report():
    signals = read(HERE / "signals.json")
    cases = historical()
    _, version = sync.frontmatter(sync.SRC.read_text(encoding="utf8"))
    if not (signals.keys() == cases.keys() == sync.SKILLS.keys() == sync.SKILL_CHECKS.keys()):
        raise ValueError("Catalog, baseline, checks and scenarios must agree")
    total = 0
    for skill, fields in signals.items():
        guide = sync.SKILL_CHECKS[skill]
        body = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf8")
        if any(guide[k] not in body for k in ("action", "verify", "when", "next")):
            raise ValueError(f"Missing delivery guidance for {skill}")
        count = 0
        for name, item, wanted in variants(fields):
            if compare(fields, item) != wanted:
                raise ValueError(f"Wrong decision for {skill}/{name}")
            count += 1
        cases[skill]["controls"] = count
        total += count
    return {"version": version, "baseline": "18.4.0", "scope": "synthetic field checks only",
            "controls": total, "skills": dict(sorted(cases.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", metavar="SKILL", help="Compare one scenario JSON object on stdin")
    args = parser.parse_args()
    if args.check:
        signals = read(HERE / "signals.json")
        if args.check not in signals:
            parser.error("Unknown skill")
        findings = compare(signals[args.check], json.load(sys.stdin))
        print(json.dumps(dict(scenario=args.check, differences=findings)))
        return int(bool(findings))
    data = report()
    target = HERE / "report.json"
    if args.write:
        target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    elif read(target) != data:
        parser.error("Report is stale. Review changes before --write")
    print(f"{len(data['skills'])} scenarios, {data['controls']} synthetic field checks. No model run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
