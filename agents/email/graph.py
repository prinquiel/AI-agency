import os
import json
from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END

from agents.email.state import EmailAgentState
from agents.email.prompts import EMAIL_AGENT_SYSTEM_PROMPT
from shared.extractor.client import extract
from shared.schemas.schemas import StripePayment
from tools.database import (
    run_query as _run_query,
    insert_record as _insert_record,
)
from tools.email import send_email as _send_email


@tool
def extract_payment(raw_stripe_event: str) -> str:
    """Extract structured payment data from a raw Stripe event JSON string."""
    try:
        result = extract(raw_stripe_event, StripePayment)
        return json.dumps(result.model_dump(), default=str)
    except Exception as e:
        return f"Extraction failed: {str(e)}"


@tool
def lookup_client(email: str) -> str:
    """Look up a client by email address in the database."""
    return _run_query(f"SELECT * FROM clients WHERE email = '{email}'")


@tool
def insert_client(name: str, email: str, stripe_customer_id: str = "") -> str:
    """Insert a new client into the database."""
    data = {"name": name, "email": email}
    if stripe_customer_id:
        data["stripe_customer_id"] = stripe_customer_id
    return _insert_record("clients", data)


@tool
def insert_payment(
    client_id: int,
    stripe_payment_id: str,
    amount: float,
    currency: str,
    status: str,
    description: str = "",
) -> str:
    """Insert a payment record into the database."""
    return _insert_record("payments", {
        "client_id": client_id,
        "stripe_payment_id": stripe_payment_id,
        "amount": amount,
        "currency": currency,
        "status": status,
        "description": description,
    })


@tool
def send_confirmation_email(
    to: str,
    client_name: str,
    amount: float,
    currency: str,
    description: str,
    status: str,
) -> str:
    """Send a payment confirmation email to the client."""
    subject = f"Payment {'Received' if status == 'succeeded' else 'Update'} - {description}"
    body = f"Hi {client_name}, your payment of {currency.upper()} {amount:,.2f} for {description} is {status.upper()}. Thank you for your business."
    return _send_email(to=to, subject=subject, body=body)


TOOLS = [extract_payment, lookup_client, insert_client, insert_payment, send_confirmation_email]

llm = ChatAnthropic(
    model="claude-sonnet-4-20250514",
    anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
).bind_tools(TOOLS)


def claude_node(state: EmailAgentState) -> dict:
    messages = [
        SystemMessage(content=EMAIL_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=f"Process this Stripe payment event:\n\n{state.stripe_event}"),
        *state.messages,
    ]
    response = llm.invoke(messages)
    return {"messages": [response], "iteration": state.iteration + 1}


def tool_node(state: EmailAgentState) -> dict:
    last_message = state.messages[-1]
    results = []
    actions = list(state.actions_taken)
    payment_data = dict(state.payment_data)

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        print(f"  -> Tool: {tool_name}")
        tool_fn = next((t for t in TOOLS if t.name == tool_name), None)
        result = tool_fn.invoke(tool_args) if tool_fn else f"Tool '{tool_name}' not found."
        print(f"     Result: {str(result)[:100]}...")
        actions.append(tool_name)
        if tool_name == "extract_payment":
            try:
                payment_data = json.loads(result)
            except Exception:
                pass
        results.append(ToolMessage(content=str(result), tool_call_id=tool_call["id"]))

    return {"messages": results, "actions_taken": actions, "payment_data": payment_data}


def response_node(state: EmailAgentState) -> dict:
    last_message = state.messages[-1]
    content = last_message.content
    if isinstance(content, list):
        content = "\n".join(
            block.get("text", "") for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return {"summary": content}


def router(state: EmailAgentState) -> Literal["tools", "response", "end"]:
    if state.iteration >= state.max_iterations:
        return "end"
    last_message = state.messages[-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "response"


def after_tools_router(state: EmailAgentState) -> Literal["claude", "end"]:
    if state.iteration >= state.max_iterations:
        return "end"
    return "claude"


def build_graph():
    graph = StateGraph(EmailAgentState)
    graph.add_node("claude", claude_node)
    graph.add_node("tools", tool_node)
    graph.add_node("response", response_node)
    graph.set_entry_point("claude")
    graph.add_conditional_edges("claude", router, {"tools": "tools", "response": "response", "end": END})
    graph.add_conditional_edges("tools", after_tools_router, {"claude": "claude", "end": END})
    graph.add_edge("response", END)
    return graph.compile()


email_graph = build_graph()
