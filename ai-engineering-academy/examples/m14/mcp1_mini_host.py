"""Run the unchanged agent loop through the Meridian MCP server."""
import asyncio
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp.client import Client
from mcp.client._memory import InMemoryTransport
from offline_agents import tools as T
from offline_agents.agent_model import RuleAgentModel
from offline_agents.loop import format_trace, run_agent
from offline_agents.mcp_wire import meridian_server


async def main():
    async with Client(InMemoryTransport(meridian_server())) as c:
        listing = await c.list_tools()
        registry = {f"meridian.{t.name}": t.name for t in listing.tools}
        routes = {key.split(".", 1)[1]: value for key, value in registry.items()}
        loop, original = asyncio.get_running_loop(), T.call_tool
        def dispatch(name, args):
            future = asyncio.run_coroutine_threadsafe(c.call_tool(routes[name], args), loop)
            result = future.result()
            return result.content[0].text, result.is_error
        T.call_tool = dispatch
        try:
            run = await asyncio.to_thread(run_agent, RuleAgentModel(), "What is the status of T-00001?", max_steps=4)
        finally: T.call_tool = original
        print("Namespaced registry:", ", ".join(sorted(registry)))
        print(format_trace(run))


if __name__ == "__main__": asyncio.run(main())
