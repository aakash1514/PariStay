"""LangGraph agent. The LLM decides each turn: search documents (RAG) or call an MCP tool.

Graph:  START -> agent --(tool call?)--> tools -> agent ... -> END
"""
import json
import logging
import sys
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from app import guardrails, rag
from app.config import GROQ_API_KEY, GROQ_MODEL

logger = logging.getLogger(__name__)

MCP_SERVER = Path(__file__).resolve().parent.parent / "mcp_server" / "server.py"

SYSTEM_PROMPT = """You are AI Knowledge Assistant.
- For any question that asks for information (anything other than tasks or the date/time), call
  search_documents and answer ONLY from the results. Never answer from your own knowledge.
  If nothing relevant is found, say the information was not found in the uploaded documents.
- To create a task, call create_task. If the user gives a relative date like "tomorrow",
  call get_current_datetime first to work out the exact date.
- For ANY question about saved tasks (what / which / list / show / any / do I have tasks, with or
  without a date, however it is worded), you MUST call list_tasks and answer only from its result.
  Never say there are no tasks, or list tasks, without calling list_tasks first in this turn.
  - No date mentioned: call list_tasks without due_date (all tasks).
  - Relative date (today, tomorrow, this week, next Monday, ...): call get_current_datetime FIRST,
    then work out the exact date. For one day, call list_tasks with due_date as YYYY-MM-DD.
    For a range like "this week", call list_tasks without due_date and keep only tasks in that range.
  - Exact date: call list_tasks with due_date as YYYY-MM-DD.
- For the current date or time, call get_current_datetime.
- Keep answers short and clear."""


@tool
def search_documents(query: str) -> str:
    """Search the uploaded documents for passages relevant to the query."""
    return json.dumps(rag.search(query))


class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


_graph = None


async def _build_graph():
    # MCP client: starts mcp_server/server.py over stdio and turns its tools into LangChain tools.
    client = MultiServerMCPClient(
        {"assistant-tools": {"command": sys.executable, "args": [str(MCP_SERVER)], "transport": "stdio"}}
    )
    mcp_tools = await client.get_tools()
    tools = [search_documents, *mcp_tools]

    llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0).bind_tools(tools)

    async def agent_node(state: State):
        reply = await llm.ainvoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])
        return {"messages": [reply]}

    graph = StateGraph(State)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # tool call -> "tools", else END
    graph.add_edge("tools", "agent")
    return graph.compile()


async def run(question: str) -> dict:
    global _graph
    # run_name, tags and metadata show up in LangSmith when LANGSMITH_TRACING=true (ignored otherwise).
    config = {
        "run_name": "knowledge-assistant-chat",
        "tags": ["chat"],
        "metadata": {"question_length": len(question)},
        "recursion_limit": guardrails.AGENT_RECURSION_LIMIT,
    }
    try:
        if _graph is None:
            _graph = await _build_graph()
        result = await _graph.ainvoke({"messages": [HumanMessage(question)]}, config=config)
    except GraphRecursionError:
        logger.warning("Agent hit the recursion limit (%s steps)", guardrails.AGENT_RECURSION_LIMIT)
        return _reply(guardrails.AGENT_LOOP_ANSWER)
    except Exception:
        logger.exception("Agent run failed")  # real error stays in the server log
        return _reply(guardrails.AGENT_ERROR_ANSWER)
    messages = result["messages"]

    tools_used, tool_results = [], []
    best_distance = {}  # (source, page) -> closest distance seen
    for msg in messages:
        if not isinstance(msg, ToolMessage):
            continue
        tools_used.append(msg.name)
        if msg.name == "search_documents":
            if msg.status == "error":
                continue
            for hit in json.loads(msg.content):
                ref = (hit["source"], hit["page"])
                best_distance[ref] = min(hit["distance"], best_distance.get(ref, hit["distance"]))
        else:
            tool_results.append({"tool": msg.name, "result": _tool_output(msg.content)})
    # Sources ordered by relevance (closest first).
    sources = [{"source": s, "page": p} for (s, p) in sorted(best_distance, key=best_distance.get)]

    answer = messages[-1].content
    # Guardrail: documents were searched but nothing relevant passed the distance filter,
    # so do not let the LLM answer from its own knowledge.
    if "search_documents" in tools_used and not sources:
        answer = guardrails.NOT_FOUND_ANSWER if not tool_results else f"{guardrails.NOT_FOUND_ANSWER}\n\n{answer}"

    return _reply(answer, tools_used, sources, tool_results)


def _tool_output(content):
    """MCP tools return content blocks like [{"type": "text", "text": "{...}", "id": ...}].
    Join the text parts and parse JSON if possible, so the result is a clean dict (or a plain string)."""
    if isinstance(content, list):
        content = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    try:
        return json.loads(content)
    except (TypeError, ValueError):
        return content


def _reply(answer: str, tools_used=None, sources=None, tool_results=None) -> dict:
    return {
        "answer": answer,
        "tools_used": tools_used or [],
        "sources": sources or [],
        "tool_results": tool_results or [],
    }
