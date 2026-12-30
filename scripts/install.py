"""Shared, fail-closed CLI for the Bash and PowerShell entry points."""
import argparse
from pathlib import Path
import re
import sys

if __package__:
    from . import managed
else:
    import managed

ROOT = Path(__file__).resolve().parents[1]
TARGETS = (".claude/skills", ".agents/skills", ".codex/skills", ".gemini/skills", ".config/opencode/skills")
PATTERN = r"[a-z0-9-]+/(?:SKILL\.md|references/[a-z0-9-]+\.md|scripts/[a-z_]+\.py)"


def allowed(name):
    return any(name.startswith(folder + "/") and re.fullmatch(PATTERN, name[len(folder)+1:])
               for folder in TARGETS)


def payload(root):
    index = managed.load(managed.safe(root, "scripts/managed.json").read_bytes())
    files = {}
    for key, expected in index.items():
        if not key.startswith("skills/"):
            continue
        relative = key[len("skills/"):]
        if not re.fullmatch(PATTERN, relative):
            raise ValueError("Invalid packaged path")
        data = managed.safe(root, key).read_bytes()
        if managed.digest(managed.normalized(data)) != expected:
            raise ValueError("Package integrity failure: " + key)
        files[relative] = data
    names = {key.split("/")[0] for key in files}
    if not names or not all(name + "/SKILL.md" in files for name in names):
        raise ValueError("Incomplete package")
    return files, names


def install(home, root=ROOT, *, dry=False, rollback=False, overwrite=False):
    tx = managed.Transaction(home, ".council-install", ".council-install/managed.json", allowed)
    if rollback:
        return tx.rollback(dry)
    files, names = payload(root)
    desired = {folder + "/" + key: data for folder in TARGETS for key, data in files.items()}
    groups = [folder + "/" + name for folder in TARGETS for name in sorted(names)]
    tx.apply(desired, groups=groups, prompt=True, dry=dry, overwrite=overwrite)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--dry-run", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--overwrite", action="store_true", help="Approve listed replacements in this installation")
    mode.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    if not args.home.is_dir() or args.home.is_symlink() or args.home.absolute().resolve() != args.home.absolute():
        raise ValueError("Use an existing physical home directory")
    install(args.home.resolve(), dry=args.dry_run, rollback=args.rollback, overwrite=args.overwrite)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
