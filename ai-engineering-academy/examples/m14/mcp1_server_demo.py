"""Build, inspect and test a small MCP server."""
import logging
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel
from offline_agents.mcp_wire import record_session

class Ticket(BaseModel):
    status: str
    priority: str
    plan: str
    resolution_hours: float

def build_server():
    s = MCPServer("meridian-support")
    @s.tool(structured_output=True)
    def lookup_ticket(ticket_id: str) -> Ticket:
        """Look up ticket status, priority, plan and resolution time by id."""
        from offline_agents import tools as T
        try: return Ticket(**T.lookup_ticket(ticket_id))
        except T.ToolError as e: raise ToolError(str(e)) from e
    @s.resource("meridian://policy/{doc_id}")
    def policy(doc_id: str) -> str:
        """Read the full text of one policy document."""
        from offline_agents import tools as T
        return T.read_doc(doc_id)
    @s.prompt()
    def triage(ticket_text: str) -> str:
        """Create a short ticket-triage prompt."""
        return f"Classify this ticket: {ticket_text}"
    return s

def main():
    logging.disable(logging.CRITICAL)
    for t in build_server()._tool_manager.list_tools(): print(t.name, t.description, t.parameters)
    for plain in (False, True):
        s = MCPServer("error-probe")
        @s.tool()
        def fail(ticket_id: str) -> str:
            """Demonstrate safe and unexpected failures."""
            if plain: raise ValueError("private detail")
            raise ToolError("ticket id is not available")
        async def call(c):
            r = await c.call_tool("fail", {"ticket_id": "T-00001"})
            return r.is_error, r.content[0].text
        print(record_session(s, call)[0])

if __name__ == "__main__": main()
