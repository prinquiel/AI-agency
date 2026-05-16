import sys
import json
from dotenv import load_dotenv
load_dotenv()

from agents.email.graph import email_graph
from agents.email.state import EmailAgentState

SAMPLE_STRIPE_EVENT = json.dumps({
    "id": "evt_test_001",
    "type": "payment_intent.succeeded",
    "data": {
        "object": {
            "id": "pi_test_001",
            "amount": 29900,
            "currency": "usd",
            "status": "succeeded",
            "description": "Pro Plan - June 2026",
            "receipt_email": "laura@startupxyz.com",
            "metadata": {
                "customer_name": "Laura Sanchez",
                "invoice_id": "INV-2026-0090"
            }
        }
    }
})


def run_email_agent(stripe_event: str) -> str:
    print()
    print("=" * 55)
    print("  Email + Stripe Agent")
    print("=" * 55)
    print()

    initial_state = EmailAgentState(stripe_event=stripe_event)
    final_state = email_graph.invoke(initial_state)

    summary = final_state.get("summary", "")
    actions = final_state.get("actions_taken", [])

    print()
    print("=" * 55)
    print("  Actions taken:", " -> ".join(actions))
    print("=" * 55)
    print()
    print(summary)
    print()
    return summary


if __name__ == "__main__":
    if len(sys.argv) > 1:
        event = sys.argv[1]
    else:
        print("No event provided - using sample Stripe event")
        event = SAMPLE_STRIPE_EVENT
    run_email_agent(event)
