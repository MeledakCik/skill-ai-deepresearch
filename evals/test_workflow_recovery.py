import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parent / "workflow-recovery" / "workflow.py"
spec = importlib.util.spec_from_file_location("workflow_fixture", path)
module = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = module
spec.loader.exec_module(module)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.flow = module.Workflow(("notes", "demo", "draft"))
        self.flow.set_permission(True)
        self.frame = self.flow.switch("notes", "demo", "draft")

    def test_account_and_stale_control(self):
        self.flow.approve(self.frame, "op1", "draft")
        self.flow.switch("notes", "other", "draft")
        with self.assertRaises(PermissionError):
            self.flow.submit(self.frame, "op1", "draft")
        with self.assertRaises(PermissionError):
            self.flow.approve(self.flow.frame, "op1", "draft")
        self.assertEqual(self.flow.receipts, {})

    def test_approval_binds_payload_and_revision(self):
        self.flow.approve(self.frame, "op1", "draft")
        with self.assertRaises(PermissionError):
            self.flow.submit(self.frame, "op1", "changed")
        self.flow.revise()
        with self.assertRaises(PermissionError):
            self.flow.submit(self.frame, "op1", "draft")
        self.assertIsNone(self.flow.accept_result(1, "old"))
        self.assertEqual(self.flow.accept_result(2, "new"), "new")

    def test_lost_response_reconciled_without_duplicate(self):
        self.flow.approve(self.frame, "op1", "draft")
        with self.assertRaises(TimeoutError):
            self.flow.submit(self.frame, "op1", "draft", lose_response=True)
        receipt = self.flow.inspect("notes", "demo", "op1")
        self.assertEqual(receipt["status"], "saved")
        self.assertEqual(self.flow.submit(self.frame, "op1", "draft"), receipt)
        self.assertEqual(len(self.flow.receipts), 1)

    def test_resume_requires_fresh_frame_and_matching_destination(self):
        checkpoint = self.flow.checkpoint(self.frame, "op1", "private draft")
        self.assertNotIn("private draft", str(checkpoint))
        self.flow.approve(self.frame, "op1", "private draft")
        self.flow.switch("notes", "someone-else", "draft")
        with self.assertRaises(PermissionError):
            self.flow.resume(self.flow.frame, checkpoint, "private draft")
        new = self.flow.switch("notes", "demo", "draft")
        self.assertEqual(self.flow.resume(new, checkpoint, "private draft"), "confirm_before_retry")
        with self.assertRaises(PermissionError):
            self.flow.submit(new, "op1", "private draft")
        self.flow.approve(new, "op1", "private draft")
        with self.assertRaises(TimeoutError):
            self.flow.submit(new, "op1", "private draft", lose_response=True)
        self.assertEqual(self.flow.resume(new, checkpoint, "private draft"), "already_saved")
        self.flow.revise()
        with self.assertRaises(ValueError):
            self.flow.resume(new, checkpoint, "private draft")
        self.flow.approve(new, "op1", "private draft")
        with self.assertRaises(ValueError):
            self.flow.submit(new, "op1", "private draft")
        self.assertEqual(len(self.flow.receipts), 1)

    def test_denial_invalidates_frame_and_receipt_access(self):
        self.flow.set_permission(False)
        with self.assertRaises(PermissionError):
            self.flow.approve(self.frame, "op1", "draft")
        with self.assertRaises(PermissionError):
            self.flow.inspect("notes", "demo", "op1")


if __name__ == "__main__":
    unittest.main()
