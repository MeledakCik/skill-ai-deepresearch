"""Loopback-only MCP HTTP fixture. Tokens are synthetic, never credentials."""
import argparse
import asyncio
import time
import uvicorn
from mcp.server import MCPServer
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    resource = f"http://127.0.0.1:{args.port}/mcp"
    issuer = f"http://127.0.0.1:{args.port}/issuer"
    receipts = {}

    class Verifier:
        async def verify_token(self, token):
            scopes = {"valid": ["records:read", "records:write"], "read-only": ["records:read"],
                      "no-scope": []}
            if token == "wrong-audience":
                return AccessToken(token=token, client_id="fixture", scopes=["records:read"],
                                   resource="http://127.0.0.1/other", expires_at=int(time.time()) + 60)
            if token not in scopes:
                return None
            return AccessToken(token=token, client_id="fixture", scopes=scopes[token],
                               resource=resource, expires_at=int(time.time()) + 60,
                               claims={"iss": issuer})

    server = MCPServer(name="http-python-fixture", version="1", token_verifier=Verifier(),
        auth=AuthSettings(issuer_url=issuer, resource_server_url=resource,
                          required_scopes=["records:read"], validate_token_resource=True),
        log_level="ERROR")

    @server.tool(name="read_record")
    def read_record(tenant: str) -> dict:
        if tenant != "demo":
            raise ValueError("out_of_scope")
        return {"status": "open"}

    @server.tool(name="write_record")
    def write_record(tenant: str, operation: str) -> dict:
        token = get_access_token()
        if tenant != "demo" or token is None or "records:write" not in token.scopes:
            raise ValueError("write_denied")
        if not operation.isalnum() or len(operation) > 50:
            raise ValueError("invalid_operation")
        receipts.setdefault(operation, {"operation": operation, "count": 1})
        return receipts[operation]

    @server.tool(name="slow_read")
    async def slow_read() -> dict:
        await asyncio.sleep(10)
        return {"status": "open"}

    @server.tool(name="get_receipt")
    def get_receipt(operation: str) -> dict:
        return receipts.get(operation, {"count": 0})

    app = server.streamable_http_app(json_response=True, stateless_http=True)
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="error")


if __name__ == "__main__":
    main()
