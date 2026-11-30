"""Test the MCP server on its own: start it over stdio, list its tools, call both.

Run from the backend folder:  python tests/mcp_test.py
"""
import asyncio
import sys
from pathlib import Path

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
            assert tools == ["create_task", "get_current_datetime"], tools

            now = await session.call_tool("get_current_datetime", {})
            print("get_current_datetime ->", now.content[0].text)
            assert not now.isError

            task = await session.call_tool("create_task", {"title": "MCP self-test task"})
            print("create_task ->", task.content[0].text)
            assert not task.isError and "created" in task.content[0].text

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
