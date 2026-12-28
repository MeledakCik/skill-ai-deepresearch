"""Python MCP client for the synthetic interoperability matrix."""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.argv[1], args=sys.argv[2:])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            tools = await client.list_tools()
            assert any(tool.name == "read_record" for tool in tools.tools)
            allowed = await client.call_tool("read_record", {"tenant": "demo", "record": "R1"})
            assert not allowed.is_error
            assert json.loads(allowed.content[0].text) == {"record": "R1", "status": "open"}
            denied = await client.call_tool("read_record", {"tenant": "other", "record": "R1"})
            assert denied.is_error
    print(json.dumps({"status": "pass", "checks": ["discovery", "allowed", "denied"]}))


if __name__ == "__main__":
    asyncio.run(main())
