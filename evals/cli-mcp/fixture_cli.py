"""A local synthetic project CLI. All state stays in the supplied test directory."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile


def emit(value, code=0):
    print(json.dumps(value, ensure_ascii=True))
    return code


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("action", choices=("inspect", "update"))
    args = parser.parse_args()
    root = Path(args.root).resolve(strict=True)
    state = root / "state.json"
    lock = root / "state.lock"
    if state.is_symlink() or lock.is_symlink() or not state.is_file() or state.stat().st_size > 32768:
        return emit({"error": "invalid_state"}, 2)
    if args.action == "inspect":
        data = json.loads(state.read_text(encoding="utf8"))
        return emit({"revision": data["revision"], "title": data["title"], "receipts": data["receipts"]})
    raw = sys.stdin.read(8193)
    if len(raw) > 8192:
        return emit({"error": "invalid_input"}, 2)
    try:
        request = json.loads(raw)
        if set(request) != {"title", "revision", "operation"}:
            raise ValueError()
        title, revision, operation = request["title"], request["revision"], request["operation"]
        if (not isinstance(title, str) or not 0 < len(title) <= 120
                or type(revision) is not int or revision < 0
                or not isinstance(operation, str) or not re.fullmatch(r"[A-Za-z0-9]{1,40}", operation)):
            raise ValueError()
    except (ValueError, TypeError):
        return emit({"error": "invalid_input"}, 2)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return emit({"error": "busy"}, 3)
    os.close(fd)
    temporary = None
    try:
        data = json.loads(state.read_text(encoding="utf8"))
        prior = data["receipts"].get(operation)
        if prior:
            if prior["title"] != title or prior["base_revision"] != revision:
                return emit({"error": "operation_conflict"}, 3)
            return emit({"receipt": prior})
        if data["revision"] != revision:
            return emit({"error": "revision_conflict"}, 3)
        receipt = {"operation": operation, "title": title, "base_revision": revision, "revision": revision + 1}
        data["revision"] += 1
        data["title"] = title
        data["receipts"][operation] = receipt
        serialized = json.dumps(data)
        if len(serialized.encode("utf8")) > 32768:
            return emit({"error": "state_limit"}, 3)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=root, delete=False) as out:
            temporary = Path(out.name)
            out.write(serialized)
        os.replace(temporary, state)
        temporary = None
        return emit({"receipt": receipt})
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit(emit({"error": "state_error"}, 4))
