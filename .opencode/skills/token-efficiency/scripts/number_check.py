"""Exact arithmetic for user-supplied records. No code, SQL or untrusted expressions are evaluated."""
from decimal import Decimal, DecimalException, localcontext, ROUND_HALF_EVEN
from fractions import Fraction
import json
import re
import sqlite3
import sys


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate data field")
    return data


def number(raw):
    if type(raw) not in (str, int) or not re.fullmatch(r"-?[0-9]{1,14}(?:\.[0-9]{1,6})?", str(raw)):
        raise ValueError("Use signed integers or decimal strings with at most six places")
    return Decimal(raw)


def compute(metric, values, unit, places=None, *, engine="decimal"):
    if not isinstance(values, list) or not 0 < len(values) <= 100000:
        raise ValueError("Expected 1 to 100000 records")
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("Specify the unit")
    if places is not None and (type(places) is not int or not 0 <= places <= 6):
        raise ValueError("Invalid rounding rule")
    # Check Decimal results against independently accumulated scaled integer ratios.
    with localcontext() as ctx:
        ctx.prec = 70
        ctx.rounding = ROUND_HALF_EVEN
        xs = list(map(number, values))
        scale = 10**6
        ints = [int(x * scale) for x in xs]
        if metric == "sum":
            result = sum(xs)
            exact = Fraction(sum(ints), scale)
        elif metric == "mean":
            result = sum(xs) / len(xs)
            exact = Fraction(sum(ints), len(xs) * scale)
        elif metric == "percent" and len(xs) == 2 and unit == "%" and xs[1] > 0:
            result = xs[0] * 100 / xs[1]
            exact = Fraction(100 * ints[0], ints[1])
        elif metric == "change_pp" and len(xs) == 4 and unit == "pp" and xs[1] > 0 and xs[3] > 0:
            result = (xs[2] / xs[3] - xs[0] / xs[1]) * 100
            a, b, c, d = ints
            exact = Fraction(100 * (c*b - a*d), b*d)
        else:
            raise ValueError("Check metric, unit, record count and positive denominators")
        if engine == "sqlite":
            if metric not in {"mean", "sum"} or sum(map(abs, ints)) >= 2**63:
                raise ValueError("Choose the decimal route for this range or metric")
            db = sqlite3.connect(":memory:")
            try:
                db.execute("CREATE TABLE records(micros INTEGER NOT NULL)")
                db.executemany("INSERT INTO records VALUES (?)", ((n,) for n in ints))
                db.execute("PRAGMA query_only=ON")
                total, count = db.execute("SELECT sum(micros), count(*) FROM records").fetchone()
                if count != len(xs) or Decimal(total) / scale != sum(xs):
                    raise ValueError("Record reconciliation failed")
                result = Decimal(total) / (scale * (count if metric == "mean" else 1))
            finally:
                db.close()
        elif engine != "decimal":
            raise ValueError("Unsupported local method")
        if places is not None:
            result = result.quantize(Decimal(1).scaleb(-places))
            exact = round(exact, places)
        if Fraction(result) != exact or result != result.quantize(Decimal("0.000001")):
            raise ValueError("Calculation mismatch or explicit rounding required")
        return number(format(result if places is not None else result.normalize(), "f"))


def verify(data, *, engine="decimal"):
    keys = {"metric", "unit", "records", "value", "places"}
    if not isinstance(data, dict) or data.keys() - keys:
        raise ValueError("Unexpected field")
    result = compute(data["metric"], data["records"], data["unit"], data.get("places"), engine=engine)
    return dict(value=format(result, "f"), metric=data["metric"], unit=data["unit"],
                matches=number(data["value"]) == result if "value" in data else None)


def execute(task):
    """Local, typed operations only. Every invocation must include a host-approved read route."""
    if __package__:
        from . import task_plan
    else:
        import task_plan
    if task.get("effect") != "read" or "skill" not in task:
        raise ValueError("Use a named skill and a read-only task")
    if task.get("denied", False) is not False:
        return {"status": "stop_denied"}
    if task_plan.mental_math.requested(task):
        return {"status": "checkpoint"}
    data = task["measurement"]
    kind = "aggregate" if data["metric"] in ("mean", "sum") else "scalar"
    if task.get("calculation", kind) != kind:
        raise ValueError("Wrong calculation type")
    routes = []
    for route in task["routes"]:
        engine = route.get("capability", route["name"])
        if engine == "decimal" or (engine == "sqlite" and kind == "aggregate"):
            routes.append(route)
    decision = task_plan.plan(dict(task, calculation=kind, routes=routes))
    if decision["next"] not in ("confirm_current_state", "switch_route"):
        return {"status": decision["next"]}
    engine = decision["capability"]
    result = verify(data, engine=engine)
    status = {None: "computed", False: "reject", True: "matched"}[result["matches"]]
    return dict(status=status, capability=engine, **result)


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin, object_pairs_hook=unique)
        report = execute(payload) if sys.argv[1:] == ["--auto"] else verify(payload)
    except (AttributeError, KeyError, ValueError, TypeError, DecimalException, sqlite3.Error):
        sys.exit("Invalid metric, records, units or precision")
    print(json.dumps(report))
    sys.exit(0 if report.get("status") in ("computed", "matched") or (
        "status" not in report and report["matches"] is not False) else 1)
