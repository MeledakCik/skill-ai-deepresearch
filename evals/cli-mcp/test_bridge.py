"""Real stdio MCP client -> adapter -> CLI -> temporary filesystem."""
import asyncio
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent


class BridgeTests(unittest.TestCase):
    def test_stdio_authorization_revision_and_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "state.json"
            state.write_text(json.dumps({"revision": 0, "title": "draft", "receipts": {}}), encoding="utf8")

            async def exercise():
                approved = {"title": "reviewed", "revision": 0, "operation": "approved1"}
                digest = hashlib.sha256(json.dumps(approved, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                params = StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py")],
                    env={"CLI_FIXTURE_ROOT": temp, "CLI_FIXTURE_APPROVED_OPERATION": "approved1", "CLI_FIXTURE_APPROVED_DIGEST": digest})
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as client:
                        await client.initialize()
                        tools = await client.list_tools()
                        self.assertEqual({t.name for t in tools.tools}, {"inspect_project", "preview_project", "update_project"})

                        async def call(name, args, error=False):
                            result = await client.call_tool(name, args)
                            self.assertEqual(bool(result.is_error), error)
                            return json.loads(result.content[0].text) if not error else None

                        before = await call("inspect_project", {})
                        self.assertEqual(before["revision"], 0)
                        preview = await call("preview_project", {"title": "reviewed", "revision": 0})
                        self.assertEqual(preview, {"before": "draft", "after": "reviewed", "base_revision": 0})
                        await call("preview_project", {"title": "stale", "revision": 1}, True)
                        self.assertEqual(await call("inspect_project", {}), before)
                        await call("update_project", {"title": "bad", "revision": 0, "operation": "unapproved"}, True)
                        request = {"title": "reviewed", "revision": 0, "operation": "approved1"}
                        receipt = await call("update_project", request)
                        self.assertEqual(await call("update_project", request), receipt)
                        await call("update_project", {**request, "title": "changed"}, True)
                        await call("update_project", {**request, "operation": "../escape"}, True)
                        after = await call("inspect_project", {})
                        self.assertEqual(after["revision"], 1)
                        self.assertEqual(after["receipts"]["approved1"], receipt["receipt"])
            asyncio.run(exercise())
            self.assertEqual(json.loads(state.read_text(encoding="utf8"))["revision"], 1)

    def test_corrupt_and_mismatched_receipts_are_rejected(self):
        from server import valid_result
        payload = dict(title="new", revision=1, operation="op1")
        receipt = dict(title="new", revision=2, base_revision=1, operation="op1")
        self.assertTrue(valid_result("update", payload, {"receipt": receipt}))
        for change in [dict(operation="other"), dict(title="wrong"), dict(revision=3),
                       dict(base_revision=True), dict(extra=1)]:
            self.assertFalse(valid_result("update", payload, {"receipt": {**receipt, **change}}))
        self.assertFalse(valid_result("inspect", None, dict(title="draft", revision=1, receipts={"op1": receipt})))

    def test_cli_rejects_malformed_input_without_write(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "state.json"
            original = json.dumps({"revision": 0, "title": "draft", "receipts": {}})
            state.write_text(original, encoding="utf8")
            result = subprocess.run([sys.executable, str(HERE / "fixture_cli.py"), "--root", temp, "update"],
                                    input="{broken", capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(state.read_text(encoding="utf8"), original)


    def test_cli_conflicts_and_literal_input(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "state.json"
            state.write_text(json.dumps({"revision": 0, "title": "draft", "receipts": {}}), encoding="utf8")

            def update(title, revision, operation):
                return subprocess.run([sys.executable, str(HERE / "fixture_cli.py"), "--root", temp, "update"],
                    input=json.dumps(dict(title=title, revision=revision, operation=operation)),
                    capture_output=True, text=True, timeout=5)

            literal = "draft & echo literal"
            first = update(literal, 0, "op1")
            self.assertEqual(first.returncode, 0)
            self.assertEqual(json.loads(state.read_text(encoding="utf8"))["title"], literal)
            conflict = update("other", 0, "op1")
            self.assertEqual(json.loads(conflict.stdout)["error"], "operation_conflict")
            stale = update("other", 0, "op2")
            self.assertEqual(json.loads(stale.stdout)["error"], "revision_conflict")
            invalid = update("other", 1, "../escape")
            self.assertEqual(json.loads(invalid.stdout)["error"], "invalid_input")
            self.assertEqual(json.loads(state.read_text(encoding="utf8"))["revision"], 1)


if __name__ == "__main__":
    unittest.main()
