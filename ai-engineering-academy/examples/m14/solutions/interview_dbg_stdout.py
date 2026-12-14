"""Debugging scenario: a stray print in a stdio MCP server corrupts the protocol channel
(stdout IS the JSON-RPC stream). Measured on this SDK (mcp 2.3.0): the client logs a JSON
parse failure quoting the noise, then drops the line; calls still work here. Not on Windows."""
import asyncio, logging, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mcp.client import Client                                       # noqa: E402
from mcp.client.stdio import StdioServerParameters                 # noqa: E402

SERVER = str(Path(__file__).resolve().parents[1] / "mcp2_stdio_server.py")
seen = []

class Grab(logging.Handler):  # catch the client's own error log so we can show the symptom
    def emit(self, record):
        seen.append(record.getMessage())

logging.getLogger("mcp.client.stdio").addHandler(Grab())

def connect(extra_arg):
    async def run():
        async with Client(StdioServerParameters(command=sys.executable, args=[SERVER, extra_arg])) as c:
            return [t.name for t in (await c.list_tools()).tools]
    return asyncio.run(run())
seen.clear()
print("noisy server (prints on stdout): tools =", connect("noisy"))
print("symptom in the client log       :", seen[0] if seen else "(none)")
seen.clear()
print("fixed server  (stderr instead) : tools =", connect(""))
print("symptom in the client log       :", seen[0] if seen else "(none) - stderr is not the protocol channel")
