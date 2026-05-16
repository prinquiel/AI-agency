import os
from tavily import TavilyClient


def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web for a query and return structured results.
    Returns a formatted string Claude can read and reason about.

    Args:
        query:       The search query string
        max_results: How many results to return (default 5)

    Returns:
        Formatted string with titles, URLs, and snippets
    """
    client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

    try:
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth="basic",
        )

        results = response.get("results", [])

        if not results:
            return "No results found for that query. Try a different search term."

        # Format results as readable text for Claude
        formatted = f"Search results for: '{query}'\n"
        formatted += "=" * 50 + "\n\n"

        for i, result in enumerate(results, 1):
            formatted += f"[{i}] {result.get('title', 'No title')}\n"
            formatted += f"URL: {result.get('url', '')}\n"
            formatted += f"Summary: {result.get('content', 'No content')}\n"
            formatted += "\n"

        return formatted

    except Exception as e:
        return f"Search failed: {str(e)}"