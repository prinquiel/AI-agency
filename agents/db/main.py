import sys
from dotenv import load_dotenv
load_dotenv()

from agents.db.graph import db_graph
from agents.db.state import DBAgentState


def run_db_agent(request: str) -> str:
    """Run the DB agent with a natural language request."""
    print()
    print("=" * 55)
    print("  Database Agent")
    print(f"  Request: {request}")
    print("=" * 55)
    print()

    initial_state = DBAgentState(request=request)
    final_state = db_graph.invoke(initial_state)

    response = final_state.get("response", "")
    is_read_only = final_state.get("is_read_only", True)

    print()
    print("=" * 55)
    print(f"  Operation type: {'READ' if is_read_only else 'WRITE'}")
    print("=" * 55)
    print()
    print(response)
    print()

    return response


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m agents.db.main 'your request here'")
        print()
        print("Examples:")
        print("  python -m agents.db.main 'Show me all clients'")
        print("  python -m agents.db.main 'What is the total revenue this month?'")
        print("  python -m agents.db.main 'Add a new client: Pedro Alvarado, pedro@tico.com'")
        sys.exit(1)

    request = sys.argv[1]
    run_db_agent(request)