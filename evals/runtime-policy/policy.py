"""Synthetic policy enforcement for a scoped agent write boundary."""
from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class Identity:
    principal: str
    tenant: str


class Policy:
    def __init__(self, grants):
        self.grants = set(grants)
        self.revision = 1
        self.approvals = set()
        self.receipts = {}
        self.records = {}
        self.audit = []

    def revoke(self, identity, scope):
        self.grants.discard((identity, scope))
        self.revision += 1
        self.approvals.clear()

    def _allowed(self, identity, tenant, scope):
        return bool(identity.principal and identity.tenant and identity.tenant == tenant
                    and (identity, scope) in self.grants)

    def _binding(self, identity, tenant, key, value, operation):
        digest = hashlib.sha256(value.encode("utf8")).hexdigest()
        return (identity, tenant, key, digest, operation, self.revision)

    def approve(self, identity, tenant, key, value, operation):
        if not self._allowed(identity, tenant, "write"):
            raise PermissionError("scope")
        binding = self._binding(identity, tenant, key, value, operation)
        self.approvals.add(binding)
        return binding

    def write(self, identity, tenant, key, value, operation, approval):
        reason = None
        if not self._allowed(identity, tenant, "write"):
            reason = "scope"
        elif approval != self._binding(identity, tenant, key, value, operation) or approval not in self.approvals:
            reason = "approval"
        elif (tenant, operation) in self.receipts and self.receipts[(tenant, operation)] != (key, value):
            reason = "operation_conflict"
        self.audit.append({"principal": identity.principal, "tenant": tenant,
                           "operation": operation, "decision": reason or "allowed"})
        if reason:
            raise PermissionError(reason)
        op = (tenant, operation)
        if op not in self.receipts:
            self.records[(tenant, key)] = value
            self.receipts[op] = (key, value)
        return {"operation": operation, "status": "saved"}

    def receipt(self, identity, tenant, operation):
        if not self._allowed(identity, tenant, "read"):
            raise PermissionError("scope")
        return self.receipts.get((tenant, operation))
