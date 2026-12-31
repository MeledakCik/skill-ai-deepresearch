"""Rank the next operation using local estimates. Never grants permission or executes a tool."""
import argparse
import json
import sys

if __package__:
    from . import tool_policy, mental_math
else:
    import tool_policy, mental_math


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



def depth(task):
    if task.get("risk") == "critical" or task["effect"] == "write" or task.get("denied"):
        return "critical"
    if task.get("conflict") or task.get("complex") or task.get("failed"):
        return "deep"
    return "quick" if task.get("simple") is True else "standard"


def reserve_for(task):
    """Honor explicit reserves. Defaults are planning heuristics, not measured provider limits."""
    budget = task["budget"]
    if "reserve" in budget:
        return units(budget["reserve"])
    percent = {"quick": 15, "standard": 25, "deep": 30, "critical": 40}[depth(task)]
    return (units(budget["tokens"]) * percent + 99) // 100


def labels(values):
    if type(values) is not list:
        raise ValueError("Expected a list of labels")
    return {label(value) for value in values}


def plan(task, skills=()):
    scope, revision = label(task["scope"]), label(task["revision"])
    effect = task["effect"]
    if effect not in ("read", "write"):
        raise ValueError("Unsupported effect")
    budget = task["budget"]
    reserve = reserve_for(task)
    capacity = units(budget["tokens"]) - reserve
    deadline, limit = units(budget["time_ms"]), units(budget["cost_units"])
    result = dict(task=label(task["task"]), scope=scope, revision=revision, depth=depth(task), reserve=reserve,
                  assumptions=sorted(labels(task.get("assumptions", []))))
    if task.get("denied", False) is not False:
        return dict(result, next="stop_denied")
    if effect == "write":
        result["operation"] = label(task["operation"])
        state = task.get("receipt", "unknown")
        if state == "confirmed":
            return dict(result, next="verify_receipt")
        if state not in ("new", "absent"):
            return dict(result, next="reconcile")
        if state == "absent" and task.get("idempotent") is not True:
            return dict(result, next="review_retry")
    if task.get("ambiguous", False) is not False:
        return dict(result, next="clarify")
    if effect == "write":
        if task.get("conflict", False) is not False:
            return dict(result, next="resolve_conflict")
        if task.get("approved") is not True:
            return dict(result, next="confirm_scope")
    if capacity < 0:
        return dict(result, next="checkpoint", reason="verification reserve unavailable")

    if not skills and "skill" in task:
        skills = [task["skill"]]
    if mental_math.requested(task):
        if any(name not in tool_policy.OWNERS for name in skills):
            raise ValueError("Unknown skill")
        if effect != "read" or task.get("failed") or len(skills) > 1:
            return dict(result, next="checkpoint", reason="review operation and dependencies")
        if task.get("calculation") is not None and task["calculation"] not in tool_policy.COMPUTE:
            raise ValueError("Unsupported calculation type")
        return dict(result, **mental_math.draft(task, result["depth"], capacity))
    typed_numeric = (any("capability" in row for row in task.get("routes", []))
                     and tool_policy.NUMERIC.search(result["task"]))
    if skills or task.get("calculation") is not None or typed_numeric:
        task, kind = tool_policy.restrict(task, skills)
        if task.get("ambiguous"):
            return dict(result, next="clarify")
        result["requirement"] = kind
        if kind in tool_policy.COMPUTE:
            # A cached narrative cannot stand in for independently checked inputs.
            task = dict(task, observations=[])

    # Keep only current verified observations. Invalidate changed dependencies before reuse.
    changed = labels(task.get("changed", []))
    sources = set()
    for item in task.get("observations", []):
        if (item.get("verified") is True and item.get("covers_task") is True
                and all(item.get(k) == result[k] for k in ("scope", "revision", "task"))
                and not changed.intersection(labels(item.get("depends_on", [])))):
            source = label(item["source"])
            if source not in changed and (not changed or "depends_on" in item):
                sources.add(source)
    if (effect == "read" and sources and task.get("conflict", False) is False
            and result["depth"] != "critical"):
        return dict(result, next="reuse", sources=sorted(sources))

    # Failed routes may be revisited only after a new observation and a new plan.
    failed = labels(task.get("failed", []))
    feasible = []
    seen = set()
    for route in task["routes"]:
        if label(route["name"]) in seen:
            raise ValueError("Duplicate route")
        seen.add(route["name"])
        if (route.get("allowed") is not True or route.get("verifiable") is not True
                or route["effect"] != effect or label(route["name"]) in failed
                or route.get("scope", scope) != scope or route.get("revision", revision) != revision):
            continue
        cost, tokens, delay = (units(route[k]) for k in ("cost_units", "tokens", "time_ms"))
        if tokens <= capacity and delay <= deadline and cost <= limit:
            feasible.append((cost, tokens, delay, route["name"]))
    if not feasible:
        return dict(result, next="checkpoint", reason="no permitted verifiable route fits")
    priority = {"cost": 0, "tokens": 1, "time": 2}[task.get("priority", "cost")]
    cost, tokens, delay, route = min(feasible, key=lambda row: (row[priority], row))
    chosen = next(r for r in task["routes"] if r["name"] == route)
    if "requirement" in result and "capability" in chosen:
        result["capability"] = chosen["capability"]
        if (len(skills) == 1 and result["requirement"] in tool_policy.COMPUTE and
                result["depth"] in ("quick", "standard") and task.get("conflict", False) is False):
            result["instructions"] = tool_policy.focus(skills[0], result["requirement"], result["capability"])
    step = "switch_route" if failed else "confirm_current_state"
    if task.get("conflict", False) is not False:
        step = "resolve_conflict"
    return dict(result, next=step, route=route,
                estimated=dict(tokens=tokens, time_ms=delay, cost_units=cost),
                remaining_before_reserve=capacity - tokens)


def batches(steps):
    """Return conservative read batches and single write barriers in input order."""
    groups, done, pending = [], set(), set()
    for step in steps:
        name = label(step["id"])
        deps = labels(step.get("requires", []))
        if name in done or not deps <= done:
            raise ValueError("Duplicate ID or missing prior dependency")
        if step["effect"] not in ("read", "write"):
            raise ValueError("Unknown effect")
        independent = step["effect"] == "read" and step.get("independent") is True
        if not independent or deps & pending:
            pending.clear()
        if not pending:
            groups.append([])
        groups[-1].append(name)
        if independent:
            pending.add(name)
        done.add(name)
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", action="store_true", help="Print an example task instead of reading stdin")
    args = parser.parse_args()
    try:
        if args.example:
            data = EXAMPLE
        else:
            def unique(pairs):
                data = dict(pairs)
                if len(data) != len(pairs):
                    raise ValueError("Duplicate task field")
                return data
            task = json.load(sys.stdin, object_pairs_hook=unique)
            data = plan(task)
            if "steps" in task and data["next"] in ("confirm_current_state", "switch_route"):
                data["suggested_groups"] = batches(task["steps"])
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        parser.error(f"Invalid input ({type(error).__name__}). See --example.")
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
