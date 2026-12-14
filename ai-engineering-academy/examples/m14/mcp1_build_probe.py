"""Print real MCP tool input schemas and contrast SDK ToolError with ValueError."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import logging
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from offline_agents.mcp_wire import meridian_server, record_session


def main():
    logging.disable(logging.CRITICAL)
    for item in meridian_server()._tool_manager.list_tools():
        print(item.name, item.parameters)

    def broken_server(plain):
        server = MCPServer("error-shapes")
        @server.tool()
        def lookup_ticket(ticket_id: str) -> str:
            """Return a fixed ticket or demonstrate an execution failure."""
            if plain:
                raise ValueError("internal detail that should stay in the log")
            raise ToolError("ticket_id is not authorized")
        return server

    for plain in (False, True):
        async def work(client):
            result = await client.call_tool("lookup_ticket", {"ticket_id": "T-00001"})
            return result.is_error, result.content[0].text
        print(record_session(broken_server(plain), work)[0])


if __name__ == "__main__":
    main()
