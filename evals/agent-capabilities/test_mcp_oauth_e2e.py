from __future__ import annotations

import base64
import asyncio
import hashlib
import logging
import secrets
import time
import unittest
from urllib.parse import parse_qs, urlencode, urlparse

import httpx2
from mcp import ClientSession
from mcp.client.auth import AuthorizationCodeResult, OAuthClientProvider, OAuthFlowError, TokenStorage
from mcp.client.streamable_http import streamable_http_client
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.auth import OAuthClientInformationFull, OAuthClientMetadata, OAuthToken
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse
from starlette.routing import Route


ISSUER = "http://testserver/"
RESOURCE = "http://testserver/mcp"
REDIRECT_URI = "http://127.0.0.1:8765/oauth/callback"
READ_SCOPE = "tickets:read"


class InMemoryOAuthStorage(TokenStorage):
    def __init__(self) -> None:
        self.tokens: OAuthToken | None = None
        self.client_info: OAuthClientInformationFull | None = None

    async def get_tokens(self) -> OAuthToken | None:
        return self.tokens

    async def set_tokens(self, tokens: OAuthToken) -> None:
        self.tokens = tokens

    async def get_client_info(self) -> OAuthClientInformationFull | None:
        return self.client_info

    async def set_client_info(self, client_info: OAuthClientInformationFull) -> None:
        self.client_info = client_info


class LocalOAuthAuthorizationFixture:
    """In-memory OAuth AS and MCP resource server served through ASGI only."""

    def __init__(self) -> None:
        self.clients: dict[str, dict[str, object]] = {}
        self.codes: dict[str, dict[str, object]] = {}
        self.refresh_tokens: dict[str, dict[str, object]] = {}
        self.access_tokens: dict[str, dict[str, object]] = {}
        self.registration_calls = 0
        self.authorization_requests: list[dict[str, str]] = []
        self.token_requests: list[dict[str, str]] = []
        self.tool_calls: list[str] = []

        self.server = MCPServer(
            name="synthetic-oauth-e2e-fixture",
            version="1.0.0",
            token_verifier=self,
            auth=AuthSettings(
                issuer_url=ISSUER,
                resource_server_url=RESOURCE,
                required_scopes=[READ_SCOPE],
                scopes_supported=[READ_SCOPE],
                validate_token_resource=True,
            ),
            log_level="ERROR",
        )

        @self.server.tool(name="read_ticket")
        def read_ticket(ticket_id: str) -> dict[str, str]:
            access_token = get_access_token()
            if access_token is None:
                raise RuntimeError("missing_access_token_context")
            self.tool_calls.append(ticket_id)
            return {"ticket_id": ticket_id, "status": "open"}

        self.app = self.server.streamable_http_app(
            streamable_http_path="/mcp",
            json_response=True,
            stateless_http=True,
            transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
        )
        self.app.router.routes.extend(
            [
                Route("/.well-known/oauth-authorization-server", self.oauth_metadata, methods=["GET"]),
                Route("/register", self.register_client, methods=["POST"]),
                Route("/authorize", self.authorize, methods=["GET"]),
                Route("/token", self.issue_token, methods=["POST"]),
            ]
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        value = self.access_tokens.get(token)
        if value is None or int(value["expires_at"]) <= int(time.time()):
            return None
        return AccessToken(
            token=token,
            client_id=str(value["client_id"]),
            scopes=list(value["scopes"]),
            resource=str(value["resource"]),
            subject="synthetic-user",
            expires_at=int(value["expires_at"]),
            claims={"iss": ISSUER.rstrip("/")},
        )

    async def oauth_metadata(self, _request: Request) -> JSONResponse:
        return JSONResponse(
            {
                "issuer": ISSUER,
                "authorization_endpoint": f"{ISSUER}authorize",
                "token_endpoint": f"{ISSUER}token",
                "registration_endpoint": f"{ISSUER}register",
                "response_types_supported": ["code"],
                "grant_types_supported": ["authorization_code", "refresh_token"],
                "token_endpoint_auth_methods_supported": ["none"],
                "code_challenge_methods_supported": ["S256"],
                "scopes_supported": [READ_SCOPE],
                "authorization_response_iss_parameter_supported": True,
            }
        )

    async def register_client(self, request: Request) -> JSONResponse:
        payload = await request.json()
        self.registration_calls += 1
        client_id = f"synthetic-client-{self.registration_calls}"
        if payload.get("token_endpoint_auth_method") != "none":
            return JSONResponse({"error": "invalid_client_metadata"}, status_code=400)
        client_info = {
            "client_id": client_id,
            "client_id_issued_at": int(time.time()),
            "redirect_uris": payload.get("redirect_uris", []),
            "grant_types": payload.get("grant_types", ["authorization_code", "refresh_token"]),
            "response_types": payload.get("response_types", ["code"]),
            "token_endpoint_auth_method": "none",
        }
        self.clients[client_id] = client_info
        return JSONResponse(client_info, status_code=201)

    async def authorize(self, request: Request):
        params = {key: value for key, value in request.query_params.items()}
        self.authorization_requests.append(params)
        client = self.clients.get(params.get("client_id", ""))
        if client is None or params.get("response_type") != "code":
            return JSONResponse({"error": "invalid_request"}, status_code=400)
        redirect_uris = client.get("redirect_uris", [])
        if params.get("redirect_uri") not in redirect_uris:
            return JSONResponse({"error": "invalid_redirect_uri"}, status_code=400)
        if params.get("resource") != RESOURCE or params.get("code_challenge_method") != "S256":
            return JSONResponse({"error": "invalid_resource_or_pkce"}, status_code=400)
        if not params.get("code_challenge") or not params.get("state"):
            return JSONResponse({"error": "missing_pkce_or_state"}, status_code=400)

        code = f"synthetic-code-{secrets.token_urlsafe(10)}"
        self.codes[code] = {
            "client_id": params["client_id"],
            "redirect_uri": params["redirect_uri"],
            "resource": params["resource"],
            "scope": params.get("scope", ""),
            "state": params["state"],
            "code_challenge": params["code_challenge"],
            "used": False,
        }
        callback = urlencode({"code": code, "state": params["state"], "iss": ISSUER})
        return RedirectResponse(f"{params['redirect_uri']}?{callback}", status_code=302)

    async def issue_token(self, request: Request) -> JSONResponse:
        form = {key: str(value) for key, value in (await request.form()).items()}
        self.token_requests.append(form)
        client_id = form.get("client_id", "")
        if form.get("grant_type") == "authorization_code":
            code = self.codes.get(form.get("code", ""))
            verifier = form.get("code_verifier", "")
            challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
            if (
                code is None
                or code["used"]
                or code["client_id"] != client_id
                or code["redirect_uri"] != form.get("redirect_uri")
                or code["resource"] != form.get("resource")
                or not secrets.compare_digest(str(code["code_challenge"]), challenge)
            ):
                return JSONResponse({"error": "invalid_grant"}, status_code=400)
            code["used"] = True
            return self.new_token(client_id, str(code["resource"]), str(code["scope"]))

        if form.get("grant_type") == "refresh_token":
            refresh_token = form.get("refresh_token", "")
            saved = self.refresh_tokens.get(refresh_token)
            if saved is None or saved["client_id"] != client_id or saved["resource"] != form.get("resource"):
                return JSONResponse({"error": "invalid_grant"}, status_code=400)
            self.refresh_tokens.pop(refresh_token)
            return self.new_token(client_id, str(saved["resource"]), str(saved["scope"]))

        return JSONResponse({"error": "unsupported_grant_type"}, status_code=400)

    def new_token(self, client_id: str, resource: str, scope: str) -> JSONResponse:
        access_token = f"synthetic-access-{secrets.token_urlsafe(10)}"
        refresh_token = f"synthetic-refresh-{secrets.token_urlsafe(10)}"
        scopes = scope.split() if scope else [READ_SCOPE]
        self.access_tokens[access_token] = {
            "client_id": client_id,
            "resource": resource,
            "scopes": scopes,
            "expires_at": int(time.time()) + 600,
        }
        self.refresh_tokens[refresh_token] = {
            "client_id": client_id,
            "resource": resource,
            "scope": " ".join(scopes),
        }
        return JSONResponse(
            {
                "access_token": access_token,
                "token_type": "Bearer",
                "expires_in": 600,
                "refresh_token": refresh_token,
                "scope": " ".join(scopes),
            }
        )


class McpOAuthEndToEndTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.fixture = LocalOAuthAuthorizationFixture()
        self.server_ready = asyncio.Event()
        self.stop_server = asyncio.Event()

        async def run_server_manager() -> None:
            async with self.fixture.server.session_manager.run():
                self.server_ready.set()
                await self.stop_server.wait()

        self.server_task = asyncio.create_task(run_server_manager())
        await self.server_ready.wait()
        self.storage = InMemoryOAuthStorage()
        self.callback: AuthorizationCodeResult | None = None
        self.break_state = False
        self.break_issuer = False
        self.authorization_urls: list[str] = []

        self.browser_http = httpx2.AsyncClient(
            base_url=ISSUER,
            transport=httpx2.ASGITransport(app=self.fixture.app),
        )

        async def redirect_handler(url: str) -> None:
            self.authorization_urls.append(url)
            response = await self.browser_http.get(url, follow_redirects=False)
            if response.status_code != 302:
                raise AssertionError(f"authorization endpoint returned {response.status_code}")
            callback_url = urlparse(response.headers["location"])
            params = parse_qs(callback_url.query)
            state = params["state"][0]
            self.callback = AuthorizationCodeResult(
                code=params["code"][0],
                state="invalid-state" if self.break_state else state,
                iss="https://wrong-issuer.fixture.test" if self.break_issuer else params["iss"][0],
            )

        async def callback_handler() -> AuthorizationCodeResult:
            if self.callback is None:
                raise AssertionError("authorization callback was not received")
            return self.callback

        provider = OAuthClientProvider(
            server_url=RESOURCE,
            client_metadata=OAuthClientMetadata(
                client_name="synthetic-e2e-client",
                redirect_uris=[REDIRECT_URI],
                token_endpoint_auth_method="none",
                grant_types=["authorization_code", "refresh_token"],
            ),
            storage=self.storage,
            redirect_handler=redirect_handler,
            callback_handler=callback_handler,
        )
        self.mcp_http = httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=self.fixture.app),
            auth=provider,
        )

    async def asyncTearDown(self) -> None:
        await self.mcp_http.aclose()
        await self.browser_http.aclose()
        self.stop_server.set()
        await self.server_task

    async def call_ticket(self):
        async with streamable_http_client(RESOURCE, http_client=self.mcp_http) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                return await session.call_tool("read_ticket", {"ticket_id": "DEMO-104"})

    async def test_discovery_pkce_code_exchange_and_mcp_call_work_end_to_end(self) -> None:
        result = await self.call_ticket()

        self.assertFalse(result.is_error)
        self.assertEqual(self.fixture.tool_calls, ["DEMO-104"])
        self.assertEqual(self.fixture.registration_calls, 1)
        self.assertEqual(len(self.fixture.authorization_requests), 1)
        self.assertEqual([request["grant_type"] for request in self.fixture.token_requests], ["authorization_code"])
        authorization = self.fixture.authorization_requests[0]
        token_request = self.fixture.token_requests[0]
        self.assertEqual(authorization["resource"], RESOURCE)
        self.assertEqual(token_request["resource"], RESOURCE)
        self.assertEqual(authorization["code_challenge_method"], "S256")
        self.assertEqual(authorization["scope"], READ_SCOPE)
        self.assertTrue(self.storage.tokens and self.storage.tokens.access_token.startswith("synthetic-access-"))
        replay = await self.browser_http.post(f"{ISSUER}token", data=token_request)
        self.assertEqual(replay.status_code, 400)
        self.assertEqual(replay.json()["error"], "invalid_grant")
        self.assertEqual(self.fixture.tool_calls, ["DEMO-104"])

    async def test_state_mismatch_stops_before_code_exchange_or_tool_call(self) -> None:
        self.break_state = True
        await self.assert_oauth_rejected_before_token_exchange()
        self.assertEqual(self.fixture.token_requests, [])
        self.assertEqual(self.fixture.tool_calls, [])

    async def test_issuer_mismatch_stops_before_code_exchange_or_tool_call(self) -> None:
        self.break_issuer = True
        await self.assert_oauth_rejected_before_token_exchange()
        self.assertEqual(self.fixture.token_requests, [])
        self.assertEqual(self.fixture.tool_calls, [])

    async def test_invalidated_access_token_refreshes_for_the_same_resource(self) -> None:
        first = await self.call_ticket()
        self.assertFalse(first.is_error)
        self.assertIsNotNone(self.storage.tokens)
        self.assertIsNotNone(self.storage.client_info)

        rejected_refresh = await self.browser_http.post(
            f"{ISSUER}token",
            data={
                "grant_type": "refresh_token",
                "client_id": self.storage.client_info.client_id,
                "refresh_token": self.storage.tokens.refresh_token,
                "resource": "http://testserver/other-resource",
            },
        )
        self.assertEqual(rejected_refresh.status_code, 400)
        self.assertEqual(rejected_refresh.json()["error"], "invalid_grant")
        self.fixture.access_tokens.pop(self.storage.tokens.access_token, None)

        second = await self.call_ticket()

        self.assertFalse(second.is_error)
        self.assertEqual(
            [request["grant_type"] for request in self.fixture.token_requests],
            ["authorization_code", "refresh_token", "refresh_token"],
        )
        self.assertEqual(
            [request["resource"] for request in self.fixture.token_requests],
            [RESOURCE, "http://testserver/other-resource", RESOURCE],
        )
        self.assertEqual(self.fixture.tool_calls, ["DEMO-104", "DEMO-104"])

    async def assert_oauth_rejected_before_token_exchange(self) -> None:
        logger = logging.getLogger("mcp.client.auth.oauth2")
        was_disabled = logger.disabled
        logger.disabled = True
        try:
            with self.assertRaises(BaseExceptionGroup) as raised:
                await self.call_ticket()
        finally:
            logger.disabled = was_disabled
        self.assertTrue(self.contains_exception(raised.exception, OAuthFlowError))

    @classmethod
    def contains_exception(cls, error: BaseException, exception_type: type[BaseException]) -> bool:
        if isinstance(error, exception_type):
            return True
        if isinstance(error, BaseExceptionGroup):
            return any(cls.contains_exception(nested, exception_type) for nested in error.exceptions)
        return False


if __name__ == "__main__":
    unittest.main()
