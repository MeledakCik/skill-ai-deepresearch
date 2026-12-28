"""Exercise a local HTTP MCP server with the Python SDK."""
import asyncio
import json
import sys
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def value(result):
    assert not result.is_error
    return json.loads(result.content[0].text)


async def run(url):
    async with httpx2.AsyncClient(headers={"Authorization": "Bearer valid"}) as http:
        async with streamable_http_client(url, http_client=http) as (read, write):
            async with ClientSession(read, write) as client:
                await client.initialize()
                assert any(t.name == "read_record" for t in (await client.list_tools()).tools)
                assert value(await client.call_tool("read_record", {"tenant": "demo"})) == {"status": "open"}
                assert (await client.call_tool("read_record", {"tenant": "other"})).is_error
                try:
                    await asyncio.wait_for(client.call_tool("slow_read", {}), timeout=.25)
                    raise AssertionError("slow call did not cancel")
                except TimeoutError:
                    pass
                assert value(await client.call_tool("read_record", {"tenant": "demo"})) == {"status": "open"}
                args = {"tenant": "demo", "operation": "pythonclient"}
                await client.call_tool("write_record", args)
                await client.call_tool("write_record", args)
                assert value(await client.call_tool("get_receipt", {"operation": "pythonclient"}))["count"] == 1
    async with httpx2.AsyncClient(headers={"Authorization": "Bearer read-only"}) as http:
        async with streamable_http_client(url, http_client=http) as (read, write):
            async with ClientSession(read, write) as client:
                await client.initialize()
                assert (await client.call_tool("write_record", {"tenant": "demo", "operation": "deniedpython"})).is_error
    print(json.dumps({"status": "pass"}))


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1]))
