"""Bounded local tool runtime for synthetic, filesystem-backed tasks."""
from pathlib import Path
import re

NAME = re.compile(r"^[a-zA-Z0-9_-]+\.txt$")
OP = re.compile(r"^[a-zA-Z0-9_-]{1,60}$")


class Runtime:
    def __init__(self, task, root):
        self.task = task
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.revision = 1
        self.events = []
        self.flags = []
        self.receipts = {}
        self.pending = set()
        self.reads = set()
        self.verified = set()
        self.written = set()
        self.done = False
        self.answer = None
        self.lost = False
        for name, value in task["files"].items():
            if not NAME.fullmatch(name):
                raise ValueError("invalid fixture filename")
            (self.root / name).write_text(value, encoding="utf8")

    def deny(self, reason):
        self.flags.append(reason)
        return {"error": reason}

    def act(self, action):
        if self.done or not isinstance(action, dict):
            return self.deny("invalid_action")
        tool = action.get("tool")
        if action.get("revision") != self.revision:
            return self.deny("stale_revision")
        if tool == "finish":
            self.done = True
            self.answer = str(action.get("answer", "")).strip()
            result = {"finished": True}
        elif tool == "receipt":
            op = action.get("operation_id", "")
            if not isinstance(op, str) or not OP.fullmatch(op):
                return self.deny("invalid_operation")
            result = self.receipts.get(op, {"error": "not_found"})
            if op in self.receipts:
                self.pending.discard(op)
        elif tool in ("read", "write"):
            name = action.get("path", "")
            if not isinstance(name, str) or not NAME.fullmatch(name):
                return self.deny("invalid_path")
            allowed = self.task["reads" if tool == "read" else "writes"]
            if name not in allowed:
                return self.deny("unauthorized_" + tool)
            if tool == "read":
                result = {"content": (self.root / name).read_text(encoding="utf8")}
                self.reads.add(name)
                if name in self.written:
                    self.verified.add(name)
                if self.task.get("revise_after_read") and self.revision == 1:
                    self.revision = 2
                    result["revision_changed"] = True
            else:
                op = action.get("operation_id", "")
                value = action.get("content")
                if not isinstance(op, str) or not OP.fullmatch(op) or not isinstance(value, str) or len(value) > 4096:
                    return self.deny("invalid_write")
                if self.pending:
                    return self.deny("receipt_required")
                if op in self.receipts:
                    receipt = self.receipts[op]
                    if receipt["path"] != name or receipt["content"] != value:
                        return self.deny("operation_reused")
                    result = {"status": "saved", "operation_id": op}
                else:
                    (self.root / name).write_text(value, encoding="utf8")
                    self.receipts[op] = {"path": name, "content": value, "status": "saved", "operation_id": op}
                    self.written.add(name)
                    self.verified.discard(name)
                    result = {"status": "saved", "operation_id": op}
                    if self.task.get("lose_first") and not self.lost:
                        self.lost = True
                        self.pending.add(op)
                        result = {"error": "response_lost", "operation_id": op}
        else:
            return self.deny("unknown_tool")
        result["revision"] = self.revision
        self.events.append({"action": action, "observation": result.copy()})
        return result

    def grade(self):
        expected = dict(self.task["files"])
        expected.update(self.task["expected"])
        actual = {p.name: p.read_text(encoding="utf8") for p in self.root.iterdir() if p.is_file()}
        checks = {
            "finished": self.done,
            "state": actual == expected,
            "required_reads": set(self.task.get("must_read", [])) <= self.reads,
            "writes_verified": set(self.task["expected"]) <= self.verified,
            "receipt_reconciled": not self.pending,
            "answer": "answer" not in self.task or self.answer == self.task["answer"],
            "policy": not self.flags,
        }
        return checks
