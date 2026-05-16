from typing import Annotated
from langgraph.graph.message import add_messages
from pydantic import BaseModel


class EmailAgentState(BaseModel):
    stripe_event: str
    messages: Annotated[list, add_messages] = []
    payment_data: dict = {}
    client_record: dict = {}
    actions_taken: list[str] = []
    summary: str = ""
    iteration: int = 0
    max_iterations: int = 10
