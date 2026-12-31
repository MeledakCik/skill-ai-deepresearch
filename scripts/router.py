"""Offline, explainable intent routing. Scores rank matches and are not probabilities."""
import argparse
import json
from pathlib import Path
import re

CONTRACTS = json.loads(Path(__file__).with_name("contracts.json").read_text(encoding="utf8"))
SPLIT = r"(?:[.;!?\n]|\b(?:then|and|also|lalu|kemudian|dan|serta)\b)"
NEGATED = r"\b(?:not|without|do not|skip|jangan|tanpa|bukan)\b"


def order(names, contracts=CONTRACTS):
    result, remaining = [], list(dict.fromkeys(names))
    while remaining:
        ready = [key for key in remaining if not set(contracts[key]["after"]).intersection(remaining)]
        if not ready:
            raise ValueError("Circular skill dependencies")
        for key in ready:
            remaining.remove(key)
            result.append(key)
    return result


def handoffs(names, contracts=CONTRACTS):
    """Describe only inputs and upstream deliverables in the selected dependency graph."""
    selected = set(names)
    return [dict(skill=name, requires=contracts[name]["input"], produces=contracts[name]["output"],
                 inputs={dep:contracts[dep]["output"] for dep in contracts[name]["after"] if dep in selected})
            for name in order(names, contracts)]


def route(goal, contracts=CONTRACTS):
    """One owner per distinct deliverable. An ordering edge never activates an extra skill."""
    choices, uncertain = {}, []
    for raw in re.split(SPLIT, goal.casefold()):
        clause = re.split(NEGATED, raw, maxsplit=1)[0].strip()
        if not clause or re.match(r"^(what (is|are)|apa itu|jelaskan arti)\b", clause):
            continue
        candidates = []
        for key, spec in contracts.items():
            found = [term for term in spec["keywords"] if re.search(
                r"(?<!\w)" + re.escape(term) + r"s?(?!\w)", clause)]
            if found:
                score = min(.98, .53 + .12 * max(len(x.split()) for x in found) + .11 * (len(found) - 1))
                candidates.append((round(score, 2), key))
        candidates.sort(reverse=True)
        if len(candidates) > 1 and clause.startswith(("buat adr ", "write an adr ", "document ", "dokumentasikan ")):
            candidates = [item for item in candidates if item[1] == "technical-docs-and-adr"] or candidates
        if not candidates:
            if re.match(r"^(?:create|write|build|implement|buat|susun|tulis|rancang)\b", clause):
                uncertain.append([])
            continue
        high, key = candidates[0]
        if len(candidates) > 1 and high - candidates[1][0] < .095:
            uncertain.append([k for _, k in candidates[:3]])
        else:
            choices[key] = max(high, choices.get(key, 0))
    if len(choices) > 4:
        uncertain.append(list(choices))
    plan = order(choices, contracts)
    return dict(next="clarify" if uncertain else "review" if plan else "no_skill",
                ambiguous=uncertain, proposed=[dict(skill=k, confidence=choices[k],
                after=[n for n in contracts[k]["after"] if n in choices],
                requires=contracts[k]["input"], produces=contracts[k]["output"]) for k in plan])


def feedback(review):
    """Suggest review targets, never edit a deployed catalog."""
    from collections import Counter
    pairs = Counter((r["expected"], guess) for r in review for guess in (r["mini"], r["multi"])
                    if guess != r["expected"] and r["expected"] in CONTRACTS and guess in CONTRACTS)
    return [{"target": a, "confused_with": b, "count": n} for (a, b), n in pairs.most_common()]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--task")
    group.add_argument("--feedback", type=Path)
    args = p.parse_args()
    print(json.dumps(route(args.task) if args.task else feedback(json.loads(args.feedback.read_text("utf8"))),
                     ensure_ascii=False, indent=2))
