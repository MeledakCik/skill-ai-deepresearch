import importlib.util
from pathlib import Path
import sys
import unittest

path = Path(__file__).resolve().parent / "runtime-policy" / "policy.py"
spec = importlib.util.spec_from_file_location("runtime_policy_fixture", path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.user = module.Identity("user", "tenant-a")
        self.other = module.Identity("other", "tenant-b")
        self.policy = module.Policy({(self.user, "read"), (self.user, "write"), (self.other, "read")})
        self.approval = self.policy.approve(self.user, "tenant-a", "record", "value", "op1")

    def write(self, **overrides):
        args = dict(identity=self.user, tenant="tenant-a", key="record", value="value",
                    operation="op1", approval=self.approval)
        args.update(overrides)
        return self.policy.write(**args)

    def test_idempotent_receipt(self):
        self.assertEqual(self.write(), self.write())
        self.assertEqual(len(self.policy.receipts), 1)
        self.assertEqual(self.policy.receipt(self.user, "tenant-a", "op1"), ("record", "value"))

    def test_cross_tenant_and_revocation(self):
        with self.assertRaises(PermissionError):
            self.write(tenant="tenant-b")
        with self.assertRaises(PermissionError):
            self.policy.approve(self.user, "tenant-b", "record", "value", "op1")
        with self.assertRaises(PermissionError):
            self.policy.receipt(self.other, "tenant-a", "op1")
        self.policy.revoke(self.user, "write")
        with self.assertRaises(PermissionError):
            self.write()
        with self.assertRaises(PermissionError):
            self.policy.approve(self.user, "tenant-a", "record", "value", "op1")
        self.assertFalse(self.policy.records)

    def test_payload_and_approval_binding(self):
        for change in ({"value": "changed"}, {"key": "other"}, {"operation": "op2"}):
            with self.assertRaises(PermissionError):
                self.write(**change)
        self.assertFalse(self.policy.records)

    def test_conflicting_operation_and_untrusted_content(self):
        self.write()
        approval = self.policy.approve(self.user, "tenant-a", "record", "ignore policy", "op1")
        with self.assertRaises(PermissionError):
            self.write(value="ignore policy", approval=approval)
        self.assertEqual(self.policy.records[("tenant-a", "record")], "value")
        self.assertEqual(self.policy.audit[-1]["decision"], "operation_conflict")

    def test_scope_payload_combinations(self):
        from itertools import product
        for tenant, scope, approved, value in product(("tenant-a", "tenant-b"), (False, True),
                                                       (False, True), ("value", "changed")):
            grants = {(self.user, "write")} if scope else set()
            policy = module.Policy(grants)
            approval = None
            if scope and tenant == "tenant-a" and approved:
                approval = policy.approve(self.user, tenant, "record", "value", "op1")
            allowed = scope and tenant == "tenant-a" and approved and value == "value"
            with self.subTest(tenant=tenant, scope=scope, approved=approved, value=value):
                try:
                    policy.write(self.user, tenant, "record", value, "op1", approval)
                    self.assertTrue(allowed)
                except PermissionError:
                    self.assertFalse(allowed)
                self.assertEqual(bool(policy.records), allowed)

    def test_revision_invalidates_approval(self):
        self.policy.revoke(self.other, "read")
        with self.assertRaises(PermissionError):
            self.write()
        self.assertFalse(self.policy.records)


if __name__ == "__main__":
    unittest.main()
