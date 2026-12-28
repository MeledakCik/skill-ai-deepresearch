"""Extract failed judge batches and merge a recorded retry without replacing valid ratings."""
import argparse
import json
from pathlib import Path
import core


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    extract = sub.add_parser("extract")
    merge = sub.add_parser("merge")
    for cmd in (extract, merge):
        cmd.add_argument("--packet", type=Path, required=True)
        cmd.add_argument("--previous", type=Path, required=True, help="Original judge output directory")
        cmd.add_argument("--out", type=Path, required=True)
    merge.add_argument("--retry-input", type=Path, required=True)
    merge.add_argument("--retry-output", type=Path, required=True)
    args = p.parse_args()
    items, _ = core.load_packet(args.packet)
    manifest = core.parse_json((args.previous / "manifest.json").read_text(encoding="utf8"))
    core.require(manifest["packet_sha256"] == core.digest(args.packet), "original packet mismatch")
    previous = core.index(core.read_lines(args.previous / "ratings.jsonl"))
    core.require(set(previous) == set(items), "original rating coverage")
    ids = list(items)
    calls = core.read_lines(args.previous / "calls.jsonl")
    offsets = list(range(0, len(ids), 5))
    core.require([call["offset"] for call in calls] == offsets, "invalid batch coverage")
    core.require(sum(c["error"] is not None for c in calls) == manifest["failed_batches"], "failure count")
    failed = []
    for offset, call in zip(offsets, calls):
        batch = ids[offset:offset + 5]
        core.require(call.get("ids", batch) == batch, "batch ID mismatch")
        for id in batch:
            ratings = core.validate_rating(items[id], previous[id])
            if call["error"] is not None:
                core.require(all(r["status"] == "ungradable" and r["note"] == call["error"]
                                 for r in ratings.values()), "retry would overwrite a valid rating")
                failed.append(id)
    core.require(bool(failed), "no failed batches to retry")
    if args.command == "extract":
        args.out.mkdir(parents=True, exist_ok=False)
        core.write_lines(args.out / "packet.jsonl", [items[id] for id in failed])
        (args.out / "manifest.json").write_text(json.dumps({
            "parent_packet_sha256": core.digest(args.packet),
            "previous_ratings_sha256": core.digest(args.previous / "ratings.jsonl"),
            "packet_sha256": core.digest(args.out / "packet.jsonl"), "ids": failed
        }, indent=2) + "\n", encoding="utf8")
        print(f"Extracted {len(failed)} failed items")
        return
    info = core.parse_json((args.retry_input / "manifest.json").read_text(encoding="utf8"))
    core.require(info["parent_packet_sha256"] == core.digest(args.packet) and
                 info["previous_ratings_sha256"] == core.digest(args.previous / "ratings.jsonl") and
                 info["packet_sha256"] == core.digest(args.retry_input / "packet.jsonl") and
                 info["ids"] == failed, "retry provenance mismatch")
    retry_manifest = core.parse_json((args.retry_output / "manifest.json").read_text(encoding="utf8"))
    core.require(retry_manifest["packet_sha256"] == info["packet_sha256"], "retry packet mismatch")
    core.require(core.read_lines(args.retry_input / "packet.jsonl") == [items[id] for id in failed],
                 "retry content mismatch")
    core.require(retry_manifest["model"] == manifest["model"] and retry_manifest["failed_batches"] == 0,
                 "retry model mismatch or failed retry")
    replacement = core.index(core.read_lines(args.retry_output / "ratings.jsonl"))
    core.require(set(replacement) == set(failed), "retry rating coverage")
    for id in failed:
        core.validate_rating(items[id], replacement[id])
        previous[id] = replacement[id]
    args.out.mkdir(parents=True, exist_ok=False)
    core.write_lines(args.out / "ratings.jsonl", [previous[id] for id in items])
    (args.out / "manifest.json").write_text(json.dumps({
        "packet_sha256": core.digest(args.packet), "previous_ratings_sha256": info["previous_ratings_sha256"],
        "retry_ratings_sha256": core.digest(args.retry_output / "ratings.jsonl"),
        "retried_ids": failed, "model": manifest["model"], "digest_format": "UTF-8 LF", "scope": "Merged failed-batch retry; original retained"
    }, indent=2) + "\n", encoding="utf8")
    print(f"Merged {len(failed)} retried items")


if __name__ == "__main__":
    main()
