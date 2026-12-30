"""Rebuild the numerical cases from the pinned Git revision, public job metadata and release ZIPs."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REV = "414be14db31d395d0981b018c0b5a756c2d0f4df"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf8")


def read(path):
    return json.loads(git("show", f"{REV}:{path}"))


def collect(jobs, downloads):
    sets = []
    def add(skill, title, instruction, items):
        assert len(items) == 18
        sets.append(dict(skill=skill, topic=title, instruction=instruction,
                         items=[dict(id=f"{title}-{i:02}", source=str(k), data=d)
                                for i, (k, d) in enumerate(items, 1)]))
    runs = []
    for run in jobs:
        jobs_data = []
        for job in run["jobs"]:
            duration = (datetime.fromisoformat(job["completed_at"]) - datetime.fromisoformat(job["started_at"])).seconds
            jobs_data.append([job["name"].split()[0], job["conclusion"], duration])
        runs.append((run["id"], jobs_data))
    add("business-intelligence", "ci",
        "GitHub jobs [label,conclusion,duration seconds]. Return [sum of non-skipped job seconds, "
        "longest successful duration or 0, number of failures]. Count concurrent jobs separately.", runs)
    diffs = []
    for rev in git("rev-list", "--first-parent", "--max-count=60", REV).splitlines():
        files = []
        for line in git("diff", "--numstat", "--no-renames", rev + "^", rev).splitlines():
            ins, out, path = line.split("\t", 2)
            if ins.isdigit() and path.endswith((".py", ".js", ".mjs", ".sh", ".ps1")):
                files.append([int(ins), int(out)])
        sample = sorted(files, key=lambda f: -sum(f))[:6]
        if sample and all(sample != old for _, old in diffs):
            diffs.append((rev, sample))
        if len(diffs) == 18:
            break
    add("release-engineering", "diff",
        "Largest changed scripts [additions, deletions] by commit, excluding binaries. For the displayed files "
        "return [total churn (additions plus deletions), net line growth, count of files with more deletions than additions].", diffs)

    deps = read("evals/mcp-interop/package-lock.json")["packages"]
    groups = []
    for name, entry in sorted(deps.items()):
        direct = entry.get("dependencies", {})
        if not name or len(direct) < 2:
            continue
        edges = {d: sorted(deps.get("node_modules/" + d, {}).get("dependencies", {})) for d in sorted(direct)}
        groups.append((name, edges))
    add("api-backend-architecture", "deps",
        "MCP lockfile. Each key is a direct dependency, listing its own declared names in the top-level lock entry. "
        "Return [direct name count, distinct second-level names excluding direct names, "
        "number of second-level names listed by at least two keys (including direct names)].", groups[:18])

    checksums = json.loads((downloads / "sha256.json").read_bytes())
    bundles = []
    for filename, digest in sorted(checksums.items()):
        if filename.startswith("platform-"):
            continue
        path = downloads / filename
        assert sha256(path.read_bytes()).hexdigest() == digest
        with ZipFile(path) as z:
            bundles.append((filename, [[m.filename.split("/")[-1], m.file_size, m.compress_size] for m in z.infolist()]))
    add("performance-and-cost-engineering", "zip",
        "Published zip members [basename, original bytes, compressed bytes]. Exclude LICENSE. Return "
        "[uncompressed bytes, bytes saved by compression excluding container overhead, "
        "number of members whose compressed size is strictly less than half the original].", bundles[:18])

    catalog = read("scripts/managed.json")
    catalog = catalog.get("files", catalog)
    docs = []
    for name in sorted(read("scripts/contracts.json"))[-18:]:
        paths = sorted(k for k in catalog if k.startswith(f"skills/{name}/") and k.endswith(".md"))
        docs.append((name, [[p.split("/")[-1], len(git("show", f"{REV}:{p}").encode())] for p in paths]))
    add("token-efficiency", "budget",
        "Skill markdown [basename, UTF-8 bytes]. Under an estimate of ceil(bytes/3) units PER FILE, return "
        "[units for SKILL.md, units for all files combined (sum rounded units), "
        "units for SKILL.md plus only the largest other file, or just SKILL.md if alone].", docs)

    a, b = [read("evals/precision/" + model + ".json")["results"] for model in ("mini", "multi")]
    matches = []
    for name in sorted(read("scripts/contracts.json"))[:18]:
        ids = sorted(key for key in a if key.startswith(name + "."))
        def rank(pred):
            return pred.index(name) + 1 if name in pred else 0
        matches.append((name, [[rank(a[k]["adaptive"]), rank(b[k]["adaptive"])] for k in ids]))
    add("agent-evaluation-observability", "pairs",
        "Matched adaptive route ranks [A,B]. Rank zero means absent from top 3. Return [A-only first-place hits, "
        "B-only first-place hits, cases where neither got the target into top 3].", matches)
    return sets


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("downloads", type=Path)
    args = parser.parse_args()
    cases = collect(json.loads((HERE / "jobs.json").read_bytes()), args.downloads)
    (HERE / "cases.json").write_bytes((json.dumps(cases, indent=2) + "\n").encode())
