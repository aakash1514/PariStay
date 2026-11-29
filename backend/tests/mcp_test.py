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

    print("MCP TEST PASSED")


if __name__ == "__main__":
    asyncio.run(main())
