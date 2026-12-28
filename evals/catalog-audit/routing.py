"""Run the catalog-description router on the existing regression set and CLI boundaries."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.sync import SKILLS

HERE = Path(__file__).resolve().parent


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    codex = shutil.which("codex")
    if not codex:
        raise SystemExit("Codex CLI required")
    prompts = read(ROOT / "evals/skill-routing/holdout-v2/prompts.jsonl")
    labels = {r["id"]: r["expected_skill"] for r in read(ROOT / "evals/skill-routing/holdout-v2/labels.jsonl")}
    extra = [r for r in read(ROOT / "evals/skill-routing/cases.jsonl") if r["id"].startswith("CLI183-")]
    prompts += [{"id": r["id"], "prompt": r["prompt"]} for r in extra]
    labels.update({r["id"]: r["expected_skill"] for r in extra})
    catalog = {k: v["description"] for k, v in SKILLS.items()}
    allowed = {*catalog, "no_skill", "clarify"}
    if len({p["id"] for p in prompts}) != len(prompts) or set(labels) != {p["id"] for p in prompts} or not set(labels.values()) <= allowed:
        raise SystemExit("Invalid routing corpus")
    args.out.mkdir(parents=True, exist_ok=False)
    manifest = {"model": args.model, "catalog_sha256": hashlib.sha256(json.dumps(catalog, sort_keys=True).encode()).hexdigest(),
                "scope": "Reused regression corpus, not an independent holdout", "seed": 1830}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    random.Random(1830).shuffle(prompts)
    rows = []
    for offset in range(0, len(prompts), 12):
        batch = prompts[offset:offset + 12]
        prompt = ("Classify each request by its single primary skill using the catalog descriptions. "
                  "Use no_skill for simple requests outside the catalog, clarify for unresolved intent. "
                  "Do not execute requests or call tools. Return JSON with predictions containing id and skill.\\n"
                  + json.dumps({"catalog": catalog, "cases": batch}, ensure_ascii=False))
        predictions = {}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                proc = subprocess.run([codex, "exec", "--ephemeral", "--skip-git-repo-check", "--sandbox",
                    "read-only", "--no-subagents", "--no-read-memories", "--ignore-user-config",
                    "--web-search", "disabled", "--json", "--model", args.model, "-"], input=prompt,
                    capture_output=True, text=True, encoding="utf8", cwd=tmp, timeout=240)
            events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
            if proc.returncode or any(e.get("item", {}).get("type") in {
                "command_execution", "mcp_tool_call", "web_search", "tool_call", "function_call"} for e in events):
                raise ValueError("tool_or_process_error")
            messages = [e["item"]["text"] for e in events if e.get("type") == "item.completed"
                        and e.get("item", {}).get("type") == "agent_message"]
            values = json.loads(messages[-1])["predictions"]
            predictions = {v["id"]: v["skill"] for v in values}
            if len(values) != len(batch) or set(predictions) != {p["id"] for p in batch} or not set(predictions.values()) <= allowed:
                raise ValueError("invalid_predictions")
        except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.TimeoutExpired):
            predictions = {}
        for case in batch:
            actual = predictions.get(case["id"])
            rows.append({"id": case["id"], "expected": labels[case["id"]], "actual": actual,
                         "correct": actual == labels[case["id"]] if actual is not None else None})
        (args.out / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf8")
        print(offset + len(batch), "/", len(prompts), flush=True)
    summary = {"cases": len(rows), "correct": sum(r["correct"] is True for r in rows),
               "incorrect": sum(r["correct"] is False for r in rows),
               "incomplete": sum(r["correct"] is None for r in rows),
               "mismatches": [r for r in rows if r["correct"] is False]}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    print(json.dumps(summary), flush=True)
    return 2 if summary["incomplete"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
