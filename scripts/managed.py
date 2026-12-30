"""Transactions over explicit managed files. Never clear a destination tree."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import sys
import uuid


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def normalized(data):
    return data.replace(b"\r\n", b"\n") if data is not None else None


def safe(root, key):
    # Reject traversal, alternate streams, aliases, links and Windows junctions.
    parts = key.split("/")
    if any(not re.fullmatch(r"[a-zA-Z0-9_.-]+", part) or part.endswith(".")
           or PurePosixPath(part).is_absolute() or Path(part).is_reserved() for part in parts):
        raise ValueError(f"Unsafe file name {key!r}")
    path = root.joinpath(*parts)
    for parent in [path, *path.parents]:
        if parent.is_symlink() or (hasattr(parent, "is_junction") and parent.is_junction()):
            raise ValueError(f"Linked destination {parent}")
        if parent == root:
            break
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"Outside destination {key}")
    return path


def read(path):
    if not path.exists():
        return None
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f"Expected regular file {path}")
    return path.read_bytes()


def replace(path, data, mode=None):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if mode is not None:
            tmp.chmod(mode)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


@contextmanager
def locked(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def manifest(files):
    return (json.dumps({"schema": 1, "files": {k: digest(normalized(v)) for k, v in files.items()}},
                       sort_keys=True, indent=2) + "\n").encode()


def load(data):
    if data is None:
        return {}
    record = json.loads(data)
    if record["schema"] != 1 or not isinstance(record["files"], dict):
        raise ValueError("Unexpected manifest schema")
    files = record["files"]
    if len({k.casefold() for k in files}) != len(files) or any(
            not re.fullmatch("[a-f0-9]{64}", h) for h in files.values()):
        raise ValueError("Invalid or ambiguous manifest")
    return files


def confirmed():
    if not sys.stdin.isatty():
        return False
    try:
        return input("Type OVERWRITE to approve the listed replacements: ") == "OVERWRITE"
    except EOFError:
        return False


class Transaction:
    def __init__(self, root, namespace, index, allowed):
        self.root = Path(root).absolute()
        if self.root.is_symlink() or self.root.resolve() != self.root:
            raise ValueError("Destination must be a physical directory")
        self.area = namespace
        self.index = index
        self.allowed = allowed

    def path(self, name):
        if name != self.index and not self.allowed(name):
            raise ValueError(f"Unmanaged target {name}")
        return safe(self.root, name)

    def state(self, name):
        return safe(self.root, self.area + "/" + name)

    def plan(self, desired, groups=()):
        raw = read(self.path(self.index))
        previous = load(raw)
        changes, conflicts = {}, set()
        for group in groups:
            folder = safe(self.root, group)
            if folder.exists() and any(folder.iterdir()) and group + "/SKILL.md" not in previous:
                conflicts.add(group)
        for name in sorted(set(desired) | set(previous)):
            current = read(self.path(name))
            new = desired.get(name)
            if normalized(current) == normalized(new):
                continue
            if current is not None and digest(normalized(current)) != previous.get(name):
                # Never remove a stale output that a user has since edited.
                if new is None:
                    print("Kept modified file", name)
                    continue
                conflicts.add(name)
            changes[name] = (current, new)
        updated = manifest(desired)
        if normalized(raw) != updated:
            changes[self.index] = raw, updated
        return changes, sorted(conflicts)

    def restore(self, txn, dry=False):
        if not re.fullmatch("[a-f0-9]{32}", txn):
            raise ValueError("Invalid backup ID")
        entries = json.loads(self.state(txn + "/journal.json").read_bytes())
        restore = []
        for name, rec in reversed(entries):
            path = self.path(name)
            actual = digest(read(path))
            if actual == rec["before"]:
                continue
            if actual != rec["after"]:
                raise ValueError(f"Local change since installation, kept {name}")
            old = read(self.state(txn + "/" + rec["before"])) if rec["before"] else None
            if digest(old) != rec["before"]:
                raise ValueError("Backup missing or damaged")
            restore.append((path, old, rec))
        if not dry:
            for path, old, rec in restore:
                if digest(read(path)) != rec["after"]:
                    raise ValueError(f"Concurrent change {path}")
                replace(path, old, rec["mode"])
        return len(restore)

    def rollback(self, dry=False):
        def undo():
            active = self.state("pending")
            marker = active if active.exists() else self.state("last")
            if not marker.exists():
                raise ValueError("No installation to restore")
            txn = marker.read_text(encoding="ascii")
            if not dry:
                self.restore(txn, dry=True)
                replace(active, txn.encode())
            count = self.restore(txn, dry)
            if not dry:
                last = self.state("last")
                if read(last) == txn.encode():
                    last.unlink()
                active.unlink(missing_ok=True)
            print("Rollback", txn, count, "files", "(preview)" if dry else "")
        if dry:
            return undo()
        with locked(self.state("lock")):
            return undo()

    def apply(self, desired, *, dry=False, overwrite=False, groups=(), prompt=False, check=False):
        if self.state("pending").exists():
            raise ValueError("Interrupted transaction. Run --rollback before continuing.")
        changes, conflicts = self.plan(desired, groups)
        for key in conflicts:
            print("Conflict", key)
        for key, (old, new) in changes.items():
            print("add" if old is None else "retire" if new is None else "update", key)
        print(len(changes), "file changes,", len(conflicts), "conflicts")
        if check and (changes or conflicts):
            raise ValueError("Generated files need review")
        if dry or (not changes and not conflicts):
            return
        needs_consent = conflicts or (prompt and any(a is not None and k != self.index for k, (a, b) in changes.items()))
        if needs_consent and not overwrite:
            if not prompt or not confirmed():
                raise ValueError("Overwrite not approved. Inspect --dry-run first.")
        with locked(self.state("lock")):
            if self.state("pending").exists() or self.plan(desired, groups) != (changes, conflicts):
                raise ValueError("Destination changed since preflight")
            txn = uuid.uuid4().hex
            self.state(txn).mkdir(mode=0o700)
            records = []
            for key, (old, new) in changes.items():
                if old is not None:
                    backup = self.state(txn + "/" + digest(old))
                    if not backup.exists():
                        replace(backup, old)
                    if digest(read(backup)) != digest(old):
                        raise ValueError("Backup failed")
                records.append((key, dict(before=digest(old), after=digest(new),
                                          mode=stat.S_IMODE(self.path(key).stat().st_mode) if old is not None else None)))
            replace(self.state(txn + "/journal.json"), json.dumps(records).encode())
            replace(self.state("pending"), txn.encode())
            try:
                # Publish a newly installed skill in one same-filesystem directory rename.
                # For upgrades keep the existing tree, including any extra personal files.
                published = set()
                for group in groups:
                    target = safe(self.root, group)
                    if target.exists():
                        continue
                    prefix = group + "/"
                    initial = [key for key, _ in records if key.startswith(prefix) and changes[key][1] is not None]
                    if not initial:
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".council-stage-") as temp:
                        skill = Path(temp) / "new"
                        for key in initial:
                            file = skill / key[len(prefix):]
                            replace(file, changes[key][1])
                            if read(file) != changes[key][1]:
                                raise ValueError("Incomplete staged skill")
                        if safe(self.root, group).exists():
                            raise ValueError("New destination appeared during commit")
                        os.replace(skill, target)
                        published.update(initial)
                for key, rec in records:
                    if key in published:
                        continue
                    target = self.path(key)
                    if digest(read(target)) != rec["before"]:
                        raise ValueError(f"Destination changed during commit {key}")
                    replace(target, changes[key][1], rec["mode"])
                    if digest(read(target)) != rec["after"]:
                        raise ValueError(f"Write verification failed {key}")
                replace(self.state("last"), txn.encode())
            except BaseException:
                self.restore(txn)
                self.state("pending").unlink()
                raise
            self.state("pending").unlink()
            print("Committed", txn)
