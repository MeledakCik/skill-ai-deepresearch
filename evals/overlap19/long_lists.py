"""Supplementary long-list challenge. Frozen after the short tasks, using the same instructions."""
import argparse
import json
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from evals.overlap19 import fixtures, collect
from evals.count19 import collect as previous
from evals.field19 import run
from evals.math19 import domain

HERE = fixtures.HERE
UNITS = {
    "academic-writing": "citation keys",
    "accessibility-engineering": "barrier IDs",
    "agent-evaluation-observability": "trace IDs",
    "ai-llm-engineering": "prompt versions",
    "ai-video-production": "shot codes",
    "android-compose": "screen tags",
    "api-backend-architecture": "request IDs",
    "application-security": "control IDs",
    "business-intelligence": "account codes",
    "codebase-memory": "decision IDs",
    "database-and-storage": "record keys",
    "debugging-and-observability": "event IDs",
    "deep-research-council": "source IDs",
    "desktop-development": "window IDs",
    "document-intelligence": "invoice codes",
    "hermes-agent": "profile keys",
    "incident-response-and-forensics": "evidence IDs",
    "infrastructure-iac": "resource tags",
    "ios-development": "view IDs",
    "localization-engineering": "translation keys",
    "mcp-server-development": "resource IDs",
    "mcp-workspace": "action IDs",
    "natural-writing": "paragraph IDs",
    "performance-and-cost-engineering": "billing codes",
    "platform-migration": "migration tickets",
    "product-discovery-and-specs": "requirement IDs",
    "project-scaffolding": "module keys",
    "release-engineering": "build tags",
    "research-data-analysis": "sample codes",
    "skill-development-and-evaluation": "test case IDs",
    "skill-security-audit": "review IDs",
    "software-testing": "test IDs",
    "technical-docs-and-adr": "document IDs",
    "token-efficiency": "context block IDs",
    "ui-component-motion": "animation keys",
    "usage-limit-recovery": "checkpoint IDs",
    "web-ui-design": "component IDs",
}


def build():
    if UNITS.keys() != domain.TASKS.keys():
        raise ValueError("Missing or stale domains")
    rng = Random(194303)
    items = []
    for i, skill in enumerate(sorted(UNITS)):
        data = dict(unit=UNITS[skill])
        pool = ["x1","X1","01","1","001","a","A","ab","AB","b","B","09","9","p","P","q","Q",None]
        for k in "ABC":
            values = rng.choices(pool, k=rng.randint(12,16))
            values[1] = values[0]
            data[k] = values
        items.append(dict(id=f"long-{i+1:02d}", skill=skill, data=data))
    return [dict(topic="long", split="challenge", method="sets", items=items[start:start+3],
                 instruction="Each case has three exports A, B, C of the named unit. Count distinct strings "
                 "[present in any of the lists (union), shared by at least two, shared by all three]. Ignore null. "
                 "Strings are case sensitive. Do not change leading zeros.") for start in range(0,len(items),3)]


def specs(single=False):
    text = (HERE / "long.json").read_text("utf8")
    if run.digest(text) != (HERE / "long.sha256").read_text().strip():
        raise ValueError("Unexpected challenge configuration")
    for n, group in enumerate(json.loads(text, object_pairs_hook=run.unique)):
        if single:
            for item in group["items"]:
                yield item["id"] + "-single", dict(group, items=[item]), True
            continue
        for guide in (bool(n % 2), not bool(n % 2)):
            yield group["items"][0]["id"] + ("-guide" if guide else "-base"), group, guide


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--out", type=Path)
    parser.add_argument("--single", action="store_true", help="Reuse the same long-list questions individually")
    args = parser.parse_args()
    if args.freeze:
        text = json.dumps(build(), separators=(",", ":"))+"\n"
        with (HERE / "long.json").open("xb") as stream:
            stream.write(text.encode())
        with (HERE / "long.sha256").open("xb") as stream:
            stream.write((run.digest(text)+"\n").encode())
        print(run.digest(text))
    else:
        previous.collect(args.out, workers=2, effort="high", cases=specs, prompt=collect.request, single=args.single)
