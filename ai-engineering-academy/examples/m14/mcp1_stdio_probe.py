"""Run an MCP server over a real stdio subprocess using the installed SDK."""
import asyncio
from pathlib import Path
import sys
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def probe():
    script = Path(__file__).with_name("mcp1_stdio_server.py")
    params = StdioServerParameters(command=sys.executable, args=[str(script)])
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as client:
            await client.discover()
            result = await client.call_tool("add", {"left": 2, "right": 3})
            print("add(2,3) =", result.structured_content["sum"])


if __name__ == "__main__":
    asyncio.run(probe())
