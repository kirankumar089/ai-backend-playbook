"""Run the Meridian server and exercise each MCP primitive in memory."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents.mcp_wire import meridian_server, record_session, format_log


async def exercise(client):
    await client.list_tools()
    await client.call_tool("lookup_ticket", {"ticket_id": "T-00001"})
    await client.list_resource_templates()
    await client.read_resource("meridian://policy/MKB-031")
    await client.list_prompts()
    await client.get_prompt("triage", {"ticket_text": "A login is failing."})
    return "recorded"


def main():
    result, log = record_session(meridian_server(), exercise)
    print(result)
    print(format_log(log, width=230))
    import json
    for direction, msg in log:  # print the tools/call pair in full, one field per line
        if msg.get("id") == 3 and direction.startswith(("client", "server")):
            print(direction, json.dumps(msg, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
