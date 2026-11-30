"""Test the MCP server on its own: start it over stdio, list its tools, call each one.

Run from the backend folder:  python tests/mcp_test.py
"""
import asyncio
import json
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).resolve().parent.parent / "mcp_server" / "server.py"


async def main():
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = sorted(t.name for t in (await session.list_tools()).tools)
            print("Tools:", tools)
            assert tools == ["create_task", "get_current_datetime", "list_tasks"], tools

            now = await session.call_tool("get_current_datetime", {})
            print("get_current_datetime ->", now.content[0].text)
            assert not now.isError

            task = await session.call_tool("create_task", {"title": "MCP self-test task"})
            print("create_task ->", task.content[0].text)
            assert not task.isError and "created" in task.content[0].text

            # list_tasks: a task due on a given date is listed for that date and not for another one
            due = (datetime.now(ZoneInfo("Asia/Kolkata")) + timedelta(days=2)).strftime("%Y-%m-%d")
            title = f"MCP list test {uuid.uuid4().hex[:6]}"
            await session.call_tool("create_task", {"title": title, "due_date": due})
            listed = await session.call_tool("list_tasks", {"due_date": due})
            print("list_tasks (due_date) ->", listed.content[0].text[:120])
            listed = json.loads(listed.content[0].text)
            assert listed["status"] == "ok" and any(t["title"] == title for t in listed["tasks"]), listed
            assert all(t["due_date"] == due for t in listed["tasks"]), listed
            all_tasks = json.loads((await session.call_tool("list_tasks", {})).content[0].text)
            assert any(t["title"] == title for t in all_tasks["tasks"]), all_tasks
            other = json.loads((await session.call_tool("list_tasks", {"due_date": "2000-01-01"})).content[0].text)
            assert not any(t["title"] == title for t in other["tasks"]), other
            bad_list = await session.call_tool("list_tasks", {"due_date": "tomorrow"})
            print("list_tasks (bad date) ->", bad_list.content[0].text)
            assert '"error"' in bad_list.content[0].text

            # Guardrails: bad input returns an error result and is not saved
            past = await session.call_tool("create_task", {"title": "Past task", "due_date": "2020-01-01"})
            print("create_task (past date) ->", past.content[0].text)
            assert '"error"' in past.content[0].text and "past" in past.content[0].text

            bad = await session.call_tool("create_task", {"title": "Bad date", "due_date": "31-12-2099"})
            print("create_task (bad date) ->", bad.content[0].text)
            assert '"error"' in bad.content[0].text

            long_title = await session.call_tool("create_task", {"title": "x" * 201})
            print("create_task (201-char title) ->", long_title.content[0].text[:80])
            assert '"error"' in long_title.content[0].text

            tz = await session.call_tool("get_current_datetime", {"timezone": "Mars/Olympus"})
            print("get_current_datetime (bad timezone) ->", tz.content[0].text)
            assert not tz.isError and "Asia/Kolkata" in tz.content[0].text and "Unknown timezone" in tz.content[0].text

    print("MCP TEST PASSED")


if __name__ == "__main__":
    asyncio.run(main())
