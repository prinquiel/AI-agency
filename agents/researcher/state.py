from typing import Annotated
from langgraph.graph.message import add_messages
from pydantic import BaseModel


class ResearchState(BaseModel):
    """
    The full state of the research agent at any point in the loop.
    Every node in the graph reads from and writes to this object.
    """

    # The original question the user asked
    # Never changes after the agent starts
    question: str

    # The full conversation history between Claude and the tools
    # add_messages is a LangGraph reducer — it appends new messages
    # instead of overwriting the whole list on every step
    messages: Annotated[list, add_messages] = []

    # Search results — list of {title, url, content} dicts
    # Populated by the search tool, read by Claude to decide what to scrape
    search_results: list[dict] = []

    # Scraped page contents — list of {url, content} dicts
    # Populated by the scrape tool, read by Claude when writing the report
    scraped_pages: list[dict] = []

    # The final markdown report
    # Empty until the writer tool is called
    report: str = ""

    # How many times the loop has run
    # Used to prevent infinite loops
    iteration: int = 0

    # Maximum iterations before force-stopping
    max_iterations: int = 10