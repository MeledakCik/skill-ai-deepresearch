"""Measure character counts only. No live model or tokenizer is involved."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from scripts import reading_plan, sync

# Identical measurement on this Git revision. Pinned so shallow CI does not need network access.
PREVIOUS = dict(revision="854bdbec744477faed07efc9bdce8be7e82e9197",
                quick=80134, standard=84094, files=102176)


def counts():
    sizes = {}
    for name, spec in sync.SKILLS.items():
        doc = (sync.ROOT / "skills" / name / "SKILL.md").read_text("utf8")
        sizes[name] = dict(files=len(doc))
        for level in ("quick", "standard"):
            task = dict(task="Review evidence", effect="read", simple=level == "quick")
            text = reading_plan.packet(name, task)["instructions"]
            required = [spec["core"],sync.SKILL_CHECKS[name]["verify"],sync.CACHE_POLICY,sync.SHIP_CHECK]
            if not all(t in text for t in required):
                raise ValueError("Missing core or review checks for " + name)
            sizes[name][level] = len(text)
    current = {k:sum(r[k] for r in sizes.values()) for k in ("quick","standard","files")}
    return dict(previous=PREVIOUS, current=current, skills=sizes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    opts = parser.parse_args()
    target = HERE / "context.json"
    data = counts()
    if opts.write:
        target.write_bytes((json.dumps(data, indent=2) + "\n").encode())
    if json.loads(target.read_bytes()) != data:
        raise ValueError("Review changed context lengths")
    print(data["current"])
