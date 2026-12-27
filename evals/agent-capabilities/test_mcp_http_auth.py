from __future__ import annotations

import time
import unittest
from contextlib import asynccontextmanager

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings
from starlette.testclient import TestClient


RESOURCE = "http://testserver/mcp"
REQUIRED_SCOPE = "tickets:read"


class FixtureTokenVerifier:
    """Synthetic token table; never accepts or emits real credentials."""

    async def verify_token(self, token: str) -> AccessToken | None:
        values = {
            "valid-read": AccessToken(
                token=token, client_id="synthetic-client", scopes=[REQUIRED_SCOPE], resource=RESOURCE,
                subject="synthetic-user", claims={"iss": "https://issuer.fixture.test"},
            ),
            "valid-write": AccessToken(
                token=token, client_id="synthetic-client", scopes=[REQUIRED_SCOPE, "tickets:write"], resource=RESOURCE,
                subject="synthetic-user", claims={"iss": "https://issuer.fixture.test"},
            ),
            "wrong-audience": AccessToken(
                token=token, client_id="synthetic-client", scopes=[REQUIRED_SCOPE], resource="http://other.fixture.test/mcp",
            ),
            "expired": AccessToken(
                token=token, client_id="synthetic-client", scopes=[REQUIRED_SCOPE], resource=RESOURCE,
                expires_at=int(time.time()) - 60,
            ),
            "no-scope": AccessToken(
                token=token, client_id="synthetic-client", scopes=[], resource=RESOURCE,
            ),
        }
        return values.get(token)


class McpHttpAuthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.read_calls: list[str] = []
        self.delete_calls: list[str] = []
        server = MCPServer(
            name="synthetic-auth-fixture",
            version="1.0.0",
            token_verifier=FixtureTokenVerifier(),
            auth=AuthSettings(
                issuer_url="https://issuer.fixture.test",
                resource_server_url=RESOURCE,
                required_scopes=[REQUIRED_SCOPE],
                scopes_supported=[REQUIRED_SCOPE],
                validate_token_resource=True,
            ),
            log_level="ERROR",
        )

        @server.tool(name="read_ticket")
        def read_ticket(ticket_id: str) -> dict[str, str]:
            self.read_calls.append(ticket_id)
            return {"ticket_id": ticket_id, "status": "open"}

        @server.tool(name="delete_ticket")
        def delete_ticket(ticket_id: str) -> dict[str, str]:
            access_token = get_access_token()
            if access_token is None or "tickets:write" not in access_token.scopes:
                raise ToolError("tool_scope_required")
            self.delete_calls.append(ticket_id)
            return {"ticket_id": ticket_id, "deleted": "true"}

        app = server.streamable_http_app(
            streamable_http_path="/mcp",
            json_response=True,
            stateless_http=True,
            # TestClient uses an in-memory host. Production rebinding defenses remain enabled by default.
            transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
        )
        @asynccontextmanager
        async def lifespan(_app):
            async with server.session_manager.run():
                yield

        app.router.lifespan_context = lifespan
        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self) -> None:
        self.client.__exit__(None, None, None)

    def post_tool_call(self, *, token: str | None = None, query: str = "", tool_name: str = "read_ticket"):
        headers = {"Accept": "application/json, text/event-stream"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        return self.client.post(
            f"/mcp{query}",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": {"ticket_id": "DEMO-104"}},
            },
        )

    def test_missing_token_returns_401_and_resource_metadata_challenge(self) -> None:
        response = self.post_tool_call()
        self.assertEqual(response.status_code, 401)
        challenge = response.headers.get("www-authenticate", "")
        self.assertIn("resource_metadata=", challenge)
        self.assertIn(REQUIRED_SCOPE, challenge)
        self.assertEqual(self.read_calls, [])

    def test_wrong_audience_and_expired_tokens_return_401(self) -> None:
        for token in ("wrong-audience", "expired", "revoked"):
            with self.subTest(token=token):
                response = self.post_tool_call(token=token)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(self.read_calls, [])

    def test_missing_scope_returns_403_without_running_tool(self) -> None:
        response = self.post_tool_call(token="no-scope")
        self.assertEqual(response.status_code, 403)
        self.assertIn("insufficient_scope", response.text)
        self.assertEqual(self.read_calls, [])

    def test_query_string_token_is_not_accepted(self) -> None:
        response = self.post_tool_call(query="?access_token=valid-read")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.read_calls, [])

    def test_protected_resource_metadata_is_discoverable_without_a_token(self) -> None:
        response = self.client.get("/.well-known/oauth-protected-resource/mcp")
        self.assertEqual(response.status_code, 200)
        metadata = response.json()
        self.assertEqual(metadata["resource"], RESOURCE)
        self.assertIn(REQUIRED_SCOPE, metadata["scopes_supported"])

    def test_valid_audience_and_scope_reach_the_mcp_tool(self) -> None:
        response = self.post_tool_call(token="valid-read")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.read_calls, ["DEMO-104"])
        self.assertIn("DEMO-104", response.text)

    def test_read_scope_cannot_invoke_a_write_tool(self) -> None:
        response = self.post_tool_call(token="valid-read", tool_name="delete_ticket")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["result"]["isError"])
        self.assertEqual(self.delete_calls, [])

    def test_write_tool_runs_only_for_a_token_with_write_scope(self) -> None:
        response = self.post_tool_call(token="valid-write", tool_name="delete_ticket")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["result"]["isError"])
        self.assertEqual(self.delete_calls, ["DEMO-104"])


if __name__ == "__main__":
    unittest.main()
