from typing import Annotated
from langgraph.graph.message import add_messages
from pydantic import BaseModel


class DBAgentState(BaseModel):
    """
    State for the database CRUD agent.
    Carries the user request and full conversation history.
    """

    # The natural language request from the user
    request: str

    # Full message history — Claude + tool results
    messages: Annotated[list, add_messages] = []

    # The final plain-English response to show the user
    response: str = ""

    # Safety flag — True if the operation was read-only
    is_read_only: bool = True

    # How many iterations the loop has run
    iteration: int = 0
    max_iterations: int = 8