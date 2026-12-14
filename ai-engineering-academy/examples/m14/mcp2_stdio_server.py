"""mcp2_stdio_server: the smallest stdio MCP server (a real subprocess). With the argument
"noisy" it prints a progress line to STDOUT before serving - and stdout is the protocol
channel. Without it, the line goes to stderr, where diagnostics belong."""
import sys

if len(sys.argv) > 1 and sys.argv[1] == "noisy":
    print("Loading model weights (should never be on stdout)...", flush=True)  # the bug
else:
    print("Loading model weights (stderr is fine)...", file=sys.stderr, flush=True)

from mcp.server.mcpserver import MCPServer  # noqa: E402
s = MCPServer("stdio-demo")


@s.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


s.run("stdio")
