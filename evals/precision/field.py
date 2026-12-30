"""Check five narrow evidence contracts against isolated files, event logs and measurements."""
from collections import Counter
from pathlib import Path
import subprocess


def current_source(repo, branch, revision, path, passage):
    """Inspect the tracked file at HEAD without checking out or mutating anything."""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                              encoding="utf8", timeout=8, check=True).stdout
    if not passage.strip() or path.startswith(("/", "-")) or ".." in Path(path).parts:
        return False
    if git("branch", "--show-current").strip() != branch or git("rev-parse", "HEAD").strip() != revision:
        return False
    if path not in git("ls-tree", "-r", "--name-only", "HEAD").splitlines():
        return False
    return passage in git("show", "HEAD:" + path)


def access(events, expected):
    """Both a denied and an allowed request are required. Truncated logs cannot pass."""
    return (len(events) == len(expected)
            and Counter((e["request"], e["resource"], e["action"]) for e in events) == Counter(expected))


def cache_summary(before, after):
    """Reject unequal workloads and empty strata before comparing latencies."""
    def profile(rows):
        if not rows or any(type(r["hit"]) is not bool or type(r["ms"]) not in (float, int)
                           or not 0 <= r["ms"] < float("inf") for r in rows):
            raise ValueError("Missing or invalid observations")
        groups = [[r["ms"] for r in rows if r["hit"] == hit] for hit in (True, False)]
        if not all(groups):
            raise ValueError("Need both hits and misses")
        return {"hit_ratio": len(groups[0]) / len(rows),
                "hit_ms": sum(groups[0]) / len(groups[0]), "miss_ms": sum(groups[1]) / len(groups[1])}
    if Counter(r["workload"] for r in before) != Counter(r["workload"] for r in after):
        raise ValueError("Unmatched workloads")
    return profile(before), profile(after)


def rights_before_render(events):
    approved, renders = set(), 0
    for event in events:
        asset = (event["asset"], event["revision"], event["usage"])
        if event["kind"] == "approved":
            approved.add(asset)
        elif event["kind"] == "revoked":
            approved.discard(asset)
        elif event["kind"] == "render":
            if asset not in approved:
                return False
            renders += 1
        else:
            return False
    return renders > 0
