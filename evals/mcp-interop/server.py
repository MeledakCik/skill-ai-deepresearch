"""Synthetic stdio MCP server for interoperability checks."""
import asyncio
from mcp.server import MCPServer

server = MCPServer(name="council-interop-python", version="1.0.0", log_level="ERROR")


@server.tool(name="read_record")
def read_record(tenant: str, record: str) -> dict[str, str]:
    if tenant != "demo" or record != "R1":
        raise ValueError("out_of_scope")
    return {"record": record, "status": "open"}


if __name__ == "__main__":
    asyncio.run(server.run_stdio_async())
