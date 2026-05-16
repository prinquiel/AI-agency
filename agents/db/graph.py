import os
from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END

from agents.db.state import DBAgentState
from agents.db.prompts import DB_AGENT_SYSTEM_PROMPT
from tools.database import (
    list_tables as _list_tables,
    run_query as _run_query,
    insert_record as _insert_record,
    update_record as _update_record,
)


# ── 1. Wrap tools for LangGraph ───────────────────────────────────────────────

@tool
def list_tables() -> str:
    """List all tables in the database with their columns. Use this to understand the schema."""
    return _list_tables()


@tool
def run_query(sql: str) -> str:
    """Execute a SELECT query and return results. Only SELECT statements allowed."""
    return _run_query(sql)


@tool
def insert_record(table: str, data: dict) -> str:
    """
    Insert a new record into a table.
    table: one of clients, payments, support_tickets
    data: dict of column names to values
    """
    return _insert_record(table, data)


@tool
def update_record(table: str, record_id: int, data: dict) -> str:
    """
    Update an existing record by ID.
    table: one of clients, payments, support_tickets
    record_id: the ID of the record to update
    data: dict of column names to new values
    """
    return _update_record(table, record_id, data)


TOOLS = [list_tables, run_query, insert_record, update_record]


# ── 2. Initialize Claude with tools ──────────────────────────────────────────

llm = ChatAnthropic(
    model="claude-sonnet-4-20250514",
    anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
).bind_tools(TOOLS)


# ── 3. Define nodes ───────────────────────────────────────────────────────────

def claude_node(state: DBAgentState) -> dict:
    """Claude reads the request and conversation history, decides what to do."""
    messages = [
        SystemMessage(content=DB_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=state.request),
        *state.messages,
    ]

    response = llm.invoke(messages)

    return {
        "messages": [response],
        "iteration": state.iteration + 1,
    }


def tool_node(state: DBAgentState) -> dict:
    """Executes whichever tool Claude picked and returns the result."""
    last_message = state.messages[-1]
    tool_calls = last_message.tool_calls

    results = []
    is_read_only = state.is_read_only

    for tool_call in tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        print(f"  → Tool: {tool_name}")
        if tool_args:
            preview = str(next(iter(tool_args.values())))[:80]
            print(f"    Args: {preview}")

        # Track if any write tools were used
        if tool_name in ["insert_record", "update_record"]:
            is_read_only = False

        tool_fn = next((t for t in TOOLS if t.name == tool_name), None)

        if tool_fn is None:
            result = f"Tool '{tool_name}' not found."
        else:
            result = tool_fn.invoke(tool_args)

        print(f"    Result: {str(result)[:100]}...")

        results.append(
            ToolMessage(
                content=str(result),
                tool_call_id=tool_call["id"],
            )
        )

    return {
        "messages": results,
        "is_read_only": is_read_only,
    }


def response_node(state: DBAgentState) -> dict:
    """
    Extracts Claude's final plain-English response from the last message.
    Called when Claude sends a text message instead of a tool call.
    """
    last_message = state.messages[-1]
    content = last_message.content

    if isinstance(content, list):
        # Extract text from content blocks
        text_parts = [
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        content = "\n".join(text_parts)

    return {"response": content}


# ── 4. Router ─────────────────────────────────────────────────────────────────

def router(state: DBAgentState) -> Literal["tools", "response", "end"]:
    """Decides what happens after Claude responds."""
    if state.iteration >= state.max_iterations:
        print(f"  ⚠ Max iterations reached.")
        return "end"

    last_message = state.messages[-1]

    # Claude made tool calls — run them
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"

    # Claude sent a plain text response — extract it and end
    return "response"


def after_tools_router(state: DBAgentState) -> Literal["claude", "end"]:
    """After tools run, go back to Claude unless max iterations hit."""
    if state.iteration >= state.max_iterations:
        return "end"
    return "claude"


# ── 5. Build graph ────────────────────────────────────────────────────────────

def build_graph():
    graph = StateGraph(DBAgentState)

    graph.add_node("claude", claude_node)
    graph.add_node("tools", tool_node)
    graph.add_node("response", response_node)

    graph.set_entry_point("claude")

    graph.add_conditional_edges(
        "claude",
        router,
        {
            "tools": "tools",
            "response": "response",
            "end": END,
        }
    )

    graph.add_conditional_edges(
        "tools",
        after_tools_router,
        {
            "claude": "claude",
            "end": END,
        }
    )

    graph.add_edge("response", END)

    return graph.compile()


db_graph = build_graph()