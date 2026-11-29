"""MCP server with two tools: create_task and get_current_datetime.

Runs over stdio. The agent starts it as a subprocess through the MCP client.
Test it alone with:  mcp dev mcp_server/server.py
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from mcp.server.fastmcp import FastMCP

TASKS_FILE = Path(__file__).resolve().parent.parent / "data" / "tasks.json"

mcp = FastMCP("assistant-tools")


def _load_tasks() -> list[dict]:
    if TASKS_FILE.exists():
        return json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    return []


@mcp.tool()
def create_task(title: str, due_date: str | None = None) -> dict:
    """Create a task. due_date is optional and must be YYYY-MM-DD."""
    tasks = _load_tasks()
    task = {
        "id": uuid.uuid4().hex[:8],
        "title": title,
        "due_date": due_date,
        "created_at": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(timespec="seconds"),
    }
    tasks.append(task)
    TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2), encoding="utf-8")
    return {"status": "created", "task": task}


@mcp.tool()
def get_current_datetime(timezone: str = "Asia/Kolkata") -> dict:
    """Return the current date and time in the given IANA timezone."""
    now = datetime.now(ZoneInfo(timezone))
    return {
        "timezone": timezone,
        "date": now.strftime("%Y-%m-%d"),
        "day": now.strftime("%A"),
        "time": now.strftime("%I:%M %p"),
    }


if __name__ == "__main__":
    mcp.run()  # stdio transport
