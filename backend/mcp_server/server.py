"""MCP server with three tools: create_task, list_tasks and get_current_datetime.

Runs over stdio. The agent starts it as a subprocess through the MCP client.
Test it alone with:  mcp dev mcp_server/server.py
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from mcp.server.fastmcp import FastMCP

TASKS_FILE = Path(__file__).resolve().parent.parent / "data" / "tasks.json"
DEFAULT_TIMEZONE = "Asia/Kolkata"
MAX_TITLE_CHARS = 200

mcp = FastMCP("assistant-tools")


def _load_tasks() -> list[dict]:
    if TASKS_FILE.exists():
        return json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    return []


def _parse_date(value: str):
    """Parse a YYYY-MM-DD date. Returns the date, or None if the format is wrong."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


@mcp.tool()
def create_task(title: str, due_date: str | None = None) -> dict:
    """Create a task. title: 1-200 characters. due_date is optional, YYYY-MM-DD, and not in the past."""
    # Guardrails: validate before saving, and return a clear error instead of storing bad data.
    title = title.strip()
    if not 1 <= len(title) <= MAX_TITLE_CHARS:
        return {"status": "error", "error": f"Task title must be 1-{MAX_TITLE_CHARS} characters."}
    if due_date:
        due = _parse_date(due_date)
        if due is None:
            return {"status": "error", "error": f"Invalid due_date '{due_date}'. Use YYYY-MM-DD."}
        today = datetime.now(ZoneInfo(DEFAULT_TIMEZONE)).date()
        if due < today:
            return {"status": "error", "error": f"due_date {due_date} is in the past (today is {today})."}

    tasks = _load_tasks()
    task = {
        "id": uuid.uuid4().hex[:8],
        "title": title,
        "due_date": due_date or None,
        "created_at": datetime.now(ZoneInfo(DEFAULT_TIMEZONE)).isoformat(timespec="seconds"),
    }
    tasks.append(task)
    TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2), encoding="utf-8")
    return {"status": "created", "task": task}


@mcp.tool()
def list_tasks(due_date: str | None = None) -> dict:
    """List the user's saved tasks. ALWAYS call this for any question about tasks, such as "what tasks do I have",
    "what is my task for tomorrow", "do I have any tasks?" or "show my tasks". Never answer a task question
    without it: it is the only way to know which tasks exist.

    due_date is optional, YYYY-MM-DD. If given, only tasks due on that date are returned; if omitted, all tasks
    are returned. For relative dates (today, tomorrow), call get_current_datetime first to get the exact date.
    """
    tasks = _load_tasks()
    if due_date:
        # Same date format check as create_task. Past dates are allowed here, since listing them is harmless.
        if _parse_date(due_date) is None:
            return {"status": "error", "error": f"Invalid due_date '{due_date}'. Use YYYY-MM-DD."}
        tasks = [t for t in tasks if t.get("due_date") == due_date]
    return {"status": "ok", "due_date": due_date or None, "count": len(tasks), "tasks": tasks}


@mcp.tool()
def get_current_datetime(timezone: str = DEFAULT_TIMEZONE) -> dict:
    """Return the current date and time in the given IANA timezone (e.g. Asia/Kolkata)."""
    note = None
    try:
        tz = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):  # guardrail: unknown timezone -> fall back to the default
        note = f"Unknown timezone '{timezone}', so {DEFAULT_TIMEZONE} was used instead."
        timezone, tz = DEFAULT_TIMEZONE, ZoneInfo(DEFAULT_TIMEZONE)
    now = datetime.now(tz)
    result = {
        "timezone": timezone,
        "date": now.strftime("%Y-%m-%d"),
        "day": now.strftime("%A"),
        "time": now.strftime("%I:%M %p"),
    }
    if note:
        result["note"] = note
    return result


if __name__ == "__main__":
    mcp.run()  # stdio transport
