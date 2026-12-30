"""Rank a bounded operation from declared facts. No tools, file reads or grants."""
import argparse
import json
import sys

EXAMPLE = {
    "task": "Compare the current report",
    "scope": "demo-team/orders",
    "revision": "r2",
    "effect": "read",
    "budget": {"tokens": 2000, "reserve": 600, "time_ms": 3000, "cost_units": 20},
    "observations": [{"scope": "demo-team/orders", "revision": "r1", "source": "report"}],
    "routes": [
        {"name": "structured", "allowed": True, "verifiable": True,
         "effect": "read", "tokens": 400, "time_ms": 1200, "cost_units": 6},
        {"name": "screen", "allowed": True, "verifiable": True,
         "effect": "read", "tokens": 1300, "time_ms": 2500, "cost_units": 12}
    ]
}


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ValueError("Expected a nonempty short label")
    return value


def units(value):
    if type(value) is not int or value < 0:
        raise ValueError("Use nonnegative integer estimates in consistent units")
    return value


def plan(task):
    """Return a suggested next check. A route is never self-authorizing."""
    scope, revision = label(task["scope"]), label(task["revision"])
    effect = task["effect"]
    if effect not in ("read", "write"):
        raise ValueError("Unsupported effect")
    budget = task["budget"]
    capacity = units(budget["tokens"]) - units(budget["reserve"])
    deadline, limit = units(budget["time_ms"]), units(budget["cost_units"])
    result = dict(task=label(task["task"]), scope=scope, revision=revision)
    if effect == "write":
        result["operation"] = label(task["operation"])
        state = task.get("receipt", "unknown")
        if state == "confirmed":
            return dict(result, next="verify_receipt")
        if state not in ("new", "absent"):
            return dict(result, next="reconcile")
        if state == "absent" and task.get("idempotent") is not True:
            return dict(result, next="review_retry")
        if task.get("approved") is not True:
            return dict(result, next="confirm_scope")

    reusable = set()
    for item in task.get("observations", []):
        if (item["scope"] == scope and item["revision"] == revision
                and item.get("task") == result["task"]
                and item.get("verified") is True and item.get("covers_task") is True):
            reusable.add(label(item["source"]))
    if effect == "read" and reusable and task.get("conflict", False) is False:
        return dict(result, next="reuse", sources=sorted(reusable))
    feasible = []
    for route in task["routes"]:
        if (route.get("allowed") is not True or route.get("verifiable") is not True
                or route["effect"] != effect):
            continue
        cost, tokens, delay = (units(route[k]) for k in ("cost_units", "tokens", "time_ms"))
        if tokens <= capacity and delay <= deadline and cost <= limit:
            feasible.append((cost, tokens, delay, label(route["name"])))
    if not feasible:
        return dict(result, next="checkpoint", reason="no permitted, verifiable route within estimates")
    cost, tokens, delay, route = min(feasible)
    return dict(result, next="confirm_current_state", route=route,
                estimated=dict(tokens=tokens, time_ms=delay, cost_units=cost),
                remaining_before_reserve=capacity - tokens)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", action="store_true", help="Print an example task instead of reading stdin")
    args = parser.parse_args()
    try:
        data = EXAMPLE if args.example else plan(json.load(sys.stdin))
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        parser.error(f"Invalid input ({type(error).__name__}). See --example.")
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
