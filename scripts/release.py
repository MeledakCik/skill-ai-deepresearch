"""Release checks for the managed source, native copies, package integrity and routing contracts."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile
from urllib.request import urlopen

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import managed, router, sync

ROOT = sync.ROOT
RULES = {"Cursor": ".cursor/rules/deep-research-domain-council.mdc",
         "Windsurf": ".windsurf/rules/deep-research-domain-council.md",
         "Cline": ".clinerules/deep-research-domain-council.md",
         "Roo Code": ".roo/rules/deep-research-domain-council.md",
         "ChatGPT": "adapters/chatgpt/INSTRUCTIONS.md"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def audit_pin(pin):
    match = re.fullmatch(r'([A-Za-z0-9_-]+)==([0-9.]+)(?:; sys_platform == "win32")?', pin)
    require(match, "Unexpected package pin")
    name, version = match.groups()
    with urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=15) as raw:
        data = json.load(raw)
    require(data["info"]["version"] == version and
            re.sub("[-_.]+", "-", data["info"]["name"].lower()) == name.lower().replace("_", "-"),
            "Registry identity mismatch " + pin)
    require(data["info"]["yanked"] is False, "Withdrawn version " + pin)
    require(isinstance(data["vulnerabilities"], list), "No advisory response " + pin)
    return [name + "==" + version + " " + v["id"] for v in data["vulnerabilities"]
            if not v.get("withdrawn")]


def audit_python():
    pins = (ROOT / "requirements-test.txt").read_text("utf8").splitlines()
    with ThreadPoolExecutor(max_workers=4) as pool:
        findings = [message for batch in pool.map(audit_pin, pins) for message in batch]
    require(not findings, "Review Python advisories: " + ", ".join(findings))
    print("PyPI advisories checked for", len(pins), "versions")


def validate():
    _, version = sync.frontmatter(sync.SRC.read_text("utf8"))
    require(re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", version), "Invalid release")
    require("## v" + version in (ROOT / "CHANGELOG.md").read_text("utf8"), "Missing changelog")
    index = managed.load((ROOT / sync.INDEX).read_bytes())
    refs = defaultdict(list)
    for path, digest in index.items():
        require(sync.allowed(path), "Unmanaged path")
        require(managed.digest(managed.normalized(managed.safe(ROOT, path).read_bytes())) == digest, path)
        if not path.startswith("skills/"):
            continue
        for base in sync.NATIVE_DIRS:
            require(index.get(base + path[6:]) == digest, "Native copy mismatch: " + path)
        if "/references/" in path:
            refs[digest].append(path)
        if path.endswith(".md"):
            body = (ROOT / path).read_text("utf8")
            links = re.findall(r"\]\(([^)]+)\)", body)
            links += re.findall(r"`(references/[a-z0-9-]+[.]md)`", body)
            for link in links:
                if "://" in link or link.startswith("#"):
                    continue
                rel = ((ROOT / path).parent / link.split("#")[0]).resolve().relative_to(ROOT).as_posix()
                require(rel in index, f"Unmanaged reference {path}: {rel}")
    router.order(list(router.CONTRACTS))
    require(router.CONTRACTS.keys() == sync.SKILLS.keys(), "Contract mismatch")
    for name, spec in router.CONTRACTS.items():
        require(all(k in sync.SKILLS for k in spec["after"]), "Unknown dependency")
        require(spec["input"] and spec["output"] and spec["keywords"], name)
    for host, file in RULES.items():
        body = (ROOT / file).read_text("utf8")
        if host == "ChatGPT":
            require(0 < len(body) <= sync.CHATGPT_LIMIT, "ChatGPT budget")
        else:
            require(all("skills/" + k + "/SKILL.md" in body for k in sync.SKILLS), host)
    pins = (ROOT / "requirements-test.txt").read_text("utf8").splitlines()
    require(all(re.fullmatch(r'[A-Za-z0-9_-]+==[0-9.]+(?:; sys_platform == "win32")?', p)
                for p in pins) and "httpx2==2.18.2" in pins, "Non-pinned test dependency")
    for project in ("evals/mcp-interop", "evals/agent-capabilities/adapters/browser"):
        packages = json.loads((ROOT / project / "package-lock.json").read_text("utf8"))["packages"]
        for path, dep in packages.items():
            if path:
                require(dep.get("integrity", "").startswith("sha512-"), "Missing package integrity")
    return {"version": version, "skills": len(sync.SKILLS), "managed_files": len(index),
            "reference_files": sum(map(len, refs.values())), "unique_content": len(refs),
            "native_copies": sync.NATIVE_DIRS, "rules": RULES, "references": dict(sorted(refs.items()))}


def archives(folder):
    hashes = json.loads((folder / "sha256.json").read_text("utf8"))
    expected = {s + ".zip" for s in sync.SKILLS} | {"platform-" + s + ".zip" for s in sync.PLATFORM_ARCHIVES}
    require(set(hashes) == expected, "Missing or extra packages")
    for name, digest in hashes.items():
        path = managed.safe(folder.resolve(), name)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, "Checksum mismatch " + name)
        with ZipFile(path) as zipfile:
            members = zipfile.namelist()
            require("LICENSE" in members and len(members) == len(set(members)) and not zipfile.testzip(), name)
            for helper in sync.HELPERS:
                require(helper in members and managed.normalized(zipfile.read(helper)) ==
                        managed.normalized((ROOT / helper).read_bytes()), "Missing or stale " + helper + " in " + name)
            require(all(not Path(k).is_absolute() and ".." not in Path(k).parts
                        and ".council-sync" not in k and "__pycache__" not in k for k in members), name)


def notes(summary):
    text = (ROOT / "CHANGELOG.md").read_text("utf8").split("## v" + summary["version"] + "\n", 1)[1]
    return "# v" + summary["version"] + "\n" + text.split("\n## v", 1)[0].rstrip() + (
        f"\n\n{summary['skills']} skills · {summary['unique_content']} unique reference documents · "
        f"{len(summary['native_copies'])} native copies.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--audit-python", action="store_true", help="Check each pinned version against PyPI")
    args = parser.parse_args()
    summary = validate()
    if args.audit_python:
        audit_python()
    if args.archives:
        archives(args.archives)
    for name, text in (("inventory.json", json.dumps(summary, indent=2) + "\n"), ("notes.md", notes(summary))):
        path = ROOT / "evals/release19" / name
        if args.write:
            path.write_text(text, "utf8")
        else:
            require(path.read_text("utf8") == text, "Refresh " + name)
    print("Release checks passed", summary["version"], summary["managed_files"], "files")
