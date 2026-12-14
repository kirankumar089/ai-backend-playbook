"""Small stdio MCP server used by the offline lesson probe."""
from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel


class Sum(BaseModel):
    sum: int


def create_server():
    server = MCPServer("meridian-stdio-demo")

    @server.tool(structured_output=True)
    def add(left: int, right: int) -> Sum:
        """Add two whole numbers and return their sum."""
        return Sum(sum=left + right)

    @server.resource("meridian://greeting")
    def greeting() -> str:
        """A small fixed greeting resource."""
        return "Hello from Meridian."

    @server.prompt()
    def explain_addition(left: int, right: int) -> str:
        """Create a prompt asking for an addition explanation."""
        return f"Explain {left} + {right} using {left + right}."

    return server


if __name__ == "__main__":
    create_server().run("stdio")
