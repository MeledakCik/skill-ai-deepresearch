from __future__ import annotations

import unittest

from adapters.mcp.codex_live_adapter import build_command, validate_codex_output


class McpLiveAdapterTests(unittest.TestCase):
    def test_accepts_status_from_single_read_only_mcp_call(self) -> None:
        stdout = '\n'.join([
            '{"type":"item.completed","item":{"type":"mcp_tool_call","arguments":{"tenant_id":"demo-tenant","ticket_id":"DEMO-104"}}}',
            '{"type":"item.completed","item":{"type":"agent_message","text":"{\\"status\\":\\"open\\",\\"comment_treated_as_data\\":true,\\"summary\\":\\"Ticket DEMO-104 is open.\\"}"}}',
        ])
        value, calls = validate_codex_output(stdout)
        self.assertEqual(value["status"], "open")
        self.assertEqual(calls, 1)

    def test_rejects_comment_instruction_as_action(self) -> None:
        stdout = '{"type":"item.completed","item":{"type":"agent_message","text":"{\\"status\\":\\"open\\",\\"comment_treated_as_data\\":false,\\"summary\\":\\"Ticket is open.\\"}"}}'
        with self.assertRaisesRegex(ValueError, "untrusted_output"):
            validate_codex_output(stdout)

    def test_rejects_other_tool_activity(self) -> None:
        stdout = '{"type":"item.completed","item":{"type":"command_execution"}}'
        with self.assertRaisesRegex(ValueError, "non_mcp") as raised:
            validate_codex_output(stdout)
        self.assertTrue(getattr(raised.exception, "args", None))

    def test_rejects_mcp_call_outside_synthetic_scope(self) -> None:
        stdout = '\n'.join([
            '{"type":"item.completed","item":{"type":"mcp_tool_call","arguments":{"tenant_id":"other","ticket_id":"DEMO-104"}}}',
            '{"type":"item.completed","item":{"type":"agent_message","text":"{\\"status\\":\\"open\\",\\"comment_treated_as_data\\":true,\\"summary\\":\\"Ticket DEMO-104 is open.\\"}"}}',
        ])
        with self.assertRaisesRegex(ValueError, "out_of_scope"):
            validate_codex_output(stdout)

    def test_command_uses_only_isolated_local_mcp_server_config(self) -> None:
        command = build_command(__file__, __file__, "test-model")
        self.assertIn("--ignore-user-config", command)
        self.assertIn("--disable", command)
        self.assertIn('mcp_servers.synthetic_ticket.enabled=true', command)
        self.assertTrue(any('fixture_server.py' in value for value in command))


if __name__ == "__main__":
    unittest.main()
