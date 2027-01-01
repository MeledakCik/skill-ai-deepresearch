"""Build an offline reading plan for one confirmed intent. Use only the repository catalog and local guide."""
import argparse
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import sync, task_plan, tool_policy


def terms(text):
    return {t for t in re.findall(r"[^\W_]+", text.casefold()) if len(t) >= 3}


def packet(name, task, limit=3400, *, decision=None):
    if name not in sync.SKILLS:
        raise ValueError("Unknown skill")
    goal = task_plan.label(task["task"])
    level = task_plan.depth(task)
    if task.get("denied", False) is not False:
        return {"next": "stop_denied"}
    if task.get("ambiguous", False) is not False:
        return {"next": "clarify"}
    if task_plan.mental_math.requested(task):
        selected = task_plan.plan(task, [name])
        out = dict(next="checkpoint", reference=None, estimated_units=0, depth=level, skill=name)
        if selected["next"] in ("clarify", "await_review"):
            return dict(out, next=selected["next"])
        if selected["next"] != "draft" or (decision and decision.get("next") != "draft"):
            return out
        out["estimated_units"] = selected["estimated_units"]
        if out["estimated_units"] <= task_plan.units(limit):
            out.update(next="inspect", instructions=selected["instructions"], verification="unverified")
            if "response_schema" in selected:
                out["response_schema"] = selected["response_schema"]
            if selected.get("batch_unit") == "case":
                out.update(batch_size=selected["batch_size"], batch_unit="case")
        return out
    root = sync.ROOT / "skills" / name
    body = (root / "SKILL.md").read_text(encoding="utf8")
    core, _, references = body.partition("## References (open only the one you need)")
    if not references:
        raise ValueError("Missing reference index")
    # Keep the complete scope, safety conditions and verification guidance at every depth.
    matches = re.findall(r"\| `(references/[^\x60]+\.md)` \| (.*?) \|", references)
    labels = dict(matches)
    labels.pop("references/math.md", None)  # Only on request for arithmetic.
    ranked = sorted(labels, key=lambda f: (-len(terms(goal) & terms(labels[f] + " " + f)), f))
    chosen = None
    if level in ("deep", "critical") and ranked:
        preferred = ranked[0]
        if terms(goal) & terms(labels[preferred] + " " + preferred) or len(ranked) == 1:
            chosen = preferred
    if level in ("quick", "standard"):
        # Routing already selected this skill. Keep its scope and evidence rules, skip discovery metadata.
        core, _ = sync.frontmatter(core)
        if (task.get("calculation") is None and not tool_policy.NUMERIC.search(goal) and not re.search(r"\d", goal)
                and not task_plan.mental_math.counting.COUNT_WORDS.search(goal)):
            core = core.replace(tool_policy.guide(name), f"Prefer {tool_policy.LABEL[tool_policy.OWNERS[name]]}.")
    if level == "quick":
        # Do not load the reference table or optional examples for a bounded request.
        core = "\n\n".join(block for block in core.split("\n\n")
                           if not block.startswith(("**Deep.**", "**Next decision.**")))
    if level == "standard":
        core = "\n\n".join(block for block in core.split("\n\n") if not block.startswith("**Deep.**"))
    if level == "critical" or (level == "deep" and not chosen):
        core = body
    elif chosen:
        core += f"\nRead next if needed: `{chosen}` — {labels[chosen]}\n"
    if (decision and decision.get("instructions") and
            decision["next"] in ("switch_route", "confirm_current_state") and
            task["effect"] == "read" and level in ("quick", "standard")):
        core = tool_policy.focus(name, decision["requirement"], decision["capability"])
        chosen = None
    instructions = core.strip()
    estimate = (len(instructions.encode("utf8")) + 2) // 3
    result = dict(skill=name, depth=level, estimated_units=estimate, reference=chosen,
                  next="inspect" if estimate <= task_plan.units(limit) else "checkpoint")
    if result["next"] == "inspect":
        result["instructions"] = instructions
    return result


def decide(agreed, checks):
    """Require locators for every requested output, independent support for critical work."""
    if not isinstance(agreed, dict) or not agreed or any(type(critical) is not bool for critical in agreed.values()):
        raise ValueError("Declare outcomes with boolean criticality")
    findings = {}
    for name in agreed:
        evidence = checks.get(name, {})
        if evidence.get("conflict"):
            findings[name] = "conflicting"
        elif evidence.get("verified") is not True or not isinstance(evidence.get("locator"), str) or not evidence["locator"].strip():
            findings[name] = "missing"
        elif agreed[name] and (not isinstance(evidence.get("independent_locator"), str)
                               or not evidence["independent_locator"].strip()
                               or evidence["independent_locator"].strip() == evidence["locator"].strip()):
            findings[name] = "independent_check_required"
    return {"complete": not findings, "unresolved": findings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", choices=sorted(sync.SKILLS))
    parser.add_argument("task")
    parser.add_argument("--depth", choices=["quick", "standard", "deep", "critical"], default="standard")
    parser.add_argument("--limit", type=int, default=3400, help="Local input units, estimated as UTF-8 bytes / 3")
    parser.add_argument("--model", help="Host model for planning only. No model is invoked.")
    parser.add_argument("--effort", choices=["low", "medium", "high"], help="Reasoning level set by the host")
    args = parser.parse_args()
    task = dict(task_plan.EXAMPLE, task=args.task, simple=args.depth == "quick", complex=args.depth == "deep",
                risk=args.depth, effect="read", model=args.model, effort=args.effort)
    result = packet(args.skill, task, args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["next"] != "inspect")


if __name__ == "__main__":
    sys.exit(main())
