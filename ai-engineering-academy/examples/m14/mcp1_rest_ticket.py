"""Expose the identical ticket lookup through a local REST route."""
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_agents import tools as agent_tools

app = FastAPI()


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str):
    try:
        return agent_tools.lookup_ticket(ticket_id)
    except agent_tools.ToolError as exc:
        raise HTTPException(status_code=404, detail="ticket not found") from exc


def main():
    with TestClient(app) as client:
        print(client.get("/tickets/T-00001").json())
        response = client.get("/tickets/nope")
        print("invalid", response.status_code)


if __name__ == "__main__":
    main()
