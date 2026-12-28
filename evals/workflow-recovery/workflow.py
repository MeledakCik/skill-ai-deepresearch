"""Synthetic cross-app workflow and recovery fixture. No device or network access."""
from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class Frame:
    app: str
    account: str
    control: str
    generation: int


class Workflow:
    def __init__(self, destination):
        self.destination = destination
        self.generation = 0
        self.revision = 1
        self.frame = None
        self.permission = False
        self.approval = None
        self.receipts = {}

    def switch(self, app, account, control):
        self.generation += 1
        self.frame = Frame(app, account, control, self.generation)
        self.approval = None
        return self.frame

    def set_permission(self, allowed):
        self.permission = allowed
        self.generation += 1
        self.frame = None
        self.approval = None

    def revise(self):
        self.revision += 1
        self.approval = None
        return self.revision

    def _binding(self, frame, operation, text):
        if not self.permission or frame is None or frame != self.frame:
            raise PermissionError("permission_or_frame")
        if (frame.app, frame.account, frame.control) != self.destination:
            raise PermissionError("wrong_destination")
        return (self.revision, frame, operation, hashlib.sha256(text.encode()).hexdigest())

    def approve(self, frame, operation, text):
        self.approval = self._binding(frame, operation, text)

    def submit(self, frame, operation, text, lose_response=False):
        binding = self._binding(frame, operation, text)
        if self.approval != binding:
            raise PermissionError("approval_mismatch")
        key = (frame.app, frame.account, operation)
        if key in self.receipts:
            if self.receipts[key]["digest"] != binding[-1]:
                raise ValueError("operation_reused")
            return self.receipts[key]
        receipt = {"operation": operation, "digest": binding[-1], "status": "saved"}
        self.receipts[key] = receipt
        if lose_response:
            raise TimeoutError("response_lost")
        return receipt

    def inspect(self, app, account, operation):
        if (app, account) != self.destination[:2] or not self.permission:
            raise PermissionError("wrong_scope")
        return self.receipts.get((app, account, operation))

    def accept_result(self, revision, value):
        return value if revision == self.revision else None
