"""Prepare blinded packets, score ratings, compare reviewers and check JSON state."""
import argparse
import json
from pathlib import Path
import sys

import core

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def write_report(path, report):
    with Path(path).open("x", encoding="utf8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("--results", type=Path, required=True)
    prep.add_argument("--out", type=Path, required=True)
    prep.add_argument("--seed", type=int, help="Reproduce a public demo. Omit for new private reviews.")
    for name in ("score", "compare", "adjudicate"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--packet", type=Path, required=True)
        cmd.add_argument("--key", type=Path, required=(name == "score"))
        cmd.add_argument("--ratings", type=Path, required=True)
        cmd.add_argument("--out", type=Path, required=True)
        if name == "score":
            cmd.add_argument("--checks", type=Path, help="JSON mapping from original case ID to state checks")
            cmd.add_argument("--observations", type=Path, help="JSONL of blinded ID and authoritative state")
        if name == "adjudicate":
            cmd.add_argument("--decisions", type=Path, required=True)
        if name in ("compare", "adjudicate"):
            cmd.add_argument("--other", type=Path, required=True)
    state = commands.add_parser("verify-state")
    state.add_argument("--spec", type=Path, required=True)
    state.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            cases = core.read_lines(ROOT / "evals/skill-routing/paired/decisions.jsonl")
            cases += core.read_lines(ROOT / "evals/catalog-audit/additions.jsonl")
            rubric_path = HERE / "rubrics.json"
            rubrics = core.parse_json(rubric_path.read_text(encoding="utf8"))
            packet = core.prepare(core.read_lines(args.results), cases, rubrics, args.out, args.seed)
            template = [{"id": p["id"], "criteria": [
                {"id": c["id"], "status": "ungradable", "evidence": "", "note": "Not yet reviewed"}
                for c in p["criteria"]]} for p in packet]
            core.write_lines(args.out / "review-template.jsonl", template)
            write_report(args.out / "manifest.json", {"schema": 1, "seed": args.seed, "digest_format": "UTF-8 LF",
                "results_sha256": core.digest(args.results), "rubrics_sha256": core.digest(rubric_path),
                "packet_sha256": core.digest(args.out / "packet.jsonl"),
                "scope": "Blinded synthetic written responses; no tool execution"})
            print(f"Prepared {len(packet)} blinded items")
        elif args.command in {"score", "compare", "adjudicate"}:
            items, key = core.load_packet(args.packet, args.key)
            ratings = core.read_lines(args.ratings)
            sources = {"packet": args.packet, "ratings": args.ratings}
            if args.command == "score":
                core.require(bool(args.checks) == bool(args.observations), "supply checks and observations together")
                specs = core.parse_json(args.checks.read_text(encoding="utf8")) if args.checks else None
                observations = core.read_lines(args.observations) if args.observations else None
                report = core.score(items, key, ratings, specs, observations)
                if args.checks:
                    sources.update(checks=args.checks, observations=args.observations)
                preview = report["counts"]
            else:
                core.require(not args.ratings.samefile(args.other), "supply two separate ratings")
                if args.command == "adjudicate":
                    sources.update(other=args.other, decisions=args.decisions)
                    rows, pending = core.adjudicate(items, ratings, core.read_lines(args.other),
                                                   core.read_lines(args.decisions))
                    args.out.mkdir(parents=True, exist_ok=False)
                    core.write_lines(args.out / "ratings.jsonl", rows)
                    write_report(args.out / "manifest.json", {
                        "source_sha256_lf": {k: core.digest(v) for k, v in sources.items()},
                        "pending": pending, "ratings_sha256_lf": core.digest(args.out / "ratings.jsonl")})
                    print(f"{len(pending)} criteria pending")
                    return 2 if pending else 0
                report = core.compare(items, ratings, core.read_lines(args.other))
                sources["other"] = args.other
                preview = {k: report[k] for k in ("n", "agreement", "kappa", "excluded_incomplete")}
            report["source_sha256_lf"] = {name: core.digest(path) for name, path in sources.items()}
            write_report(args.out, report)
            print(json.dumps(preview))
        else:
            spec = core.parse_json(args.spec.read_text(encoding="utf8"))
            state = core.parse_json(args.state.read_text(encoding="utf8"))
            checks = core.verify_state(spec, state)
            print(json.dumps({"checks": checks}, indent=2))
            if any(c["critical"] and c["status"] == "fail" for c in checks):
                return 1
            if any(c["critical"] and c["status"] == "incomplete" for c in checks):
                return 2
    except (ValueError, KeyError, TypeError, OSError, OverflowError, AttributeError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
