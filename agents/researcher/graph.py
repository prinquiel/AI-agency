import os
from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END

from agents.researcher.state import ResearchState
from agents.researcher.prompts import RESEARCHER_SYSTEM_PROMPT
from tools.search import web_search as _web_search
from tools.scrape import scrape_url as _scrape_url
from tools.writer import write_report as _write_report


# ── 1. Wrap tools for LangGraph ───────────────────────────────────────────────
# LangGraph needs tools decorated with @tool so it can
# extract their name, description, and arguments schema
# to pass to Claude automatically

@tool
def web_search(query: str) -> str:
    """Search the web for information on a topic. Use this first."""
    return _web_search(query)


@tool
def scrape_url(url: str) -> str:
    """Read the full content of a webpage. Use after searching."""
    return _scrape_url(url)


@tool
def write_report(content: str) -> str:
    """
    Write the final markdown research report and finish.
    Call this only when you have enough information.
    The content must be a complete, well-structured markdown report.
    """
    return _write_report(content)


TOOLS = [web_search, scrape_url, write_report]


# ── 2. Initialize Claude with tools bound ────────────────────────────────────
# bind_tools tells Claude what tools exist and their schemas
# Claude will decide when and how to call them

llm = ChatAnthropic(
    model="claude-sonnet-4-20250514",
    anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
).bind_tools(TOOLS)


# ── 3. Define the nodes ──────────────────────────────────────────────────────

def claude_node(state: ResearchState) -> dict:
    """
    The brain node. Claude reads the full message history
    and decides what to do next — which tool to call, or
    whether it has enough info to write the report.
    """
    # Build the message list for this turn
    messages = [
        SystemMessage(content=RESEARCHER_SYSTEM_PROMPT),
        HumanMessage(content=f"Research this topic thoroughly: {state.question}"),
        *state.messages,
    ]

    response = llm.invoke(messages)

    # Increment iteration counter
    return {
        "messages": [response],
        "iteration": state.iteration + 1,
    }


def tool_node(state: ResearchState) -> dict:
    """
    The action node. Executes whichever tool Claude picked,
    then returns the result as a ToolMessage so Claude can read it.
    """
    # Get the last message — it contains Claude's tool call
    last_message = state.messages[-1]
    tool_calls = last_message.tool_calls

    results = []
    new_search_results = list(state.search_results)
    new_scraped_pages = list(state.scraped_pages)
    report = state.report

    for tool_call in tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        print(f"  → Calling tool: {tool_name}")
        if tool_args:
            first_arg = next(iter(tool_args.values()))
            preview = str(first_arg)[:80]
            print(f"    Args: {preview}")

        # Find and run the matching tool
        tool_fn = next((t for t in TOOLS if t.name == tool_name), None)

        if tool_fn is None:
            result = f"Tool '{tool_name}' not found."
        else:
            result = tool_fn.invoke(tool_args)

        # Store results in state for reference
        if tool_name == "web_search":
            new_search_results.append({
                "query": tool_args.get("query", ""),
                "results": result,
            })
        elif tool_name == "scrape_url":
            new_scraped_pages.append({
                "url": tool_args.get("url", ""),
                "content": result,
            })
        elif tool_name == "write_report":
            report = tool_args.get("content", "")

        # Wrap result as ToolMessage so Claude can read it
        results.append(
            ToolMessage(
                content=result,
                tool_call_id=tool_call["id"],
            )
        )

        print(f"    Result preview: {str(result)[:100]}...")

    return {
        "messages": results,
        "search_results": new_search_results,
        "scraped_pages": new_scraped_pages,
        "report": report,
    }


# ── 4. Define the router ─────────────────────────────────────────────────────

def router(state: ResearchState) -> Literal["tools", "end"]:
    """
    Reads Claude's last message and decides what happens next.
    """
    if state.iteration >= state.max_iterations:
        print(f"  ⚠ Max iterations ({state.max_iterations}) reached. Stopping.")
        return "end"

    last_message = state.messages[-1]

    # If no tool calls — Claude gave a plain text response, we're done
    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        return "end"

    # Always run tools — including write_report
    # The tool_node handles write_report and sets state.report
    return "tools"

# ── 5. Build the graph ───────────────────────────────────────────────────────

def after_tools_router(state: ResearchState) -> Literal["claude", "end"]:
    """
    After tools run, check if write_report was just called.
    If yes, end. If no, go back to Claude.
    """
    # If report has content, write_report was called — we're done
    if state.report:
        return "end"
    return "claude"


def build_graph():
    graph = StateGraph(ResearchState)

    # Add nodes
    graph.add_node("claude", claude_node)
    graph.add_node("tools", tool_node)

    # Entry point
    graph.set_entry_point("claude")

    # Claude → router decides what's next
    graph.add_conditional_edges(
        "claude",
        router,
        {
            "tools": "tools",
            "end": END,
        }
    )

    # After tools → check if write_report was called
    graph.add_conditional_edges(
        "tools",
        after_tools_router,
        {
            "claude": "claude",
            "end": END,
        }
    )

    return graph.compile()


# Compile once at import time
researcher_graph = build_graph()