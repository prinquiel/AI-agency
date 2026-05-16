import sys
import os
from dotenv import load_dotenv
load_dotenv()

from langchain_core.messages import HumanMessage
from agents.researcher.graph import researcher_graph
from agents.researcher.state import ResearchState


def run_researcher(question: str) -> str:
    """
    Run the research agent on a question.
    Returns the path to the written report.
    """
    print()
    print("=" * 55)
    print("  Research Agent")
    print(f"  Question: {question}")
    print("=" * 55)
    print()

    # Initialize state with the question
    initial_state = ResearchState(question=question)

    # Run the graph — invoke runs to completion and returns final state
    print("Starting research loop...\n")
    final_state = researcher_graph.invoke(initial_state)

    print()
    print("=" * 55)

    report = final_state.get("report", "")

    if report:
        print("  Report written successfully")
        output_files = sorted(
            [f for f in os.listdir("output") if f.endswith(".md")],
            key=lambda f: os.path.getmtime(f"output/{f}"),
            reverse=True,
        )
        if output_files:
            latest = f"output/{output_files[0]}"
            print(f"  File: {latest}")
            print("=" * 55)
            print()
            return latest
    else:
        print("  No report was written.")
        print("=" * 55)

    return ""

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m agents.researcher.main 'your question here'")
        print()
        print("Example:")
        print("  python -m agents.researcher.main 'What are FastAPI security best practices?'")
        sys.exit(1)

    question = sys.argv[1]
    report_path = run_researcher(question)

    if report_path:
        print(f"Done. Report saved to: {report_path}")
        print()
        print("Preview:")
        print("-" * 55)
        with open(report_path) as f:
            preview = f.read(800)
        print(preview)
        print("...")