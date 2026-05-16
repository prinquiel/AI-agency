from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


# ─── Invoice ────────────────────────────────────────────────

class LineItem(BaseModel):
    description: str = Field(min_length=1)
    quantity: float
    unit_price: float
    total: float


class Invoice(BaseModel):
    invoice_number: str = Field(min_length=1)
    vendor_name: str = Field(min_length=1)
    vendor_email: Optional[str] = None
    client_name: str = Field(min_length=1)
    issue_date: str = Field(min_length=1, description="ISO format: YYYY-MM-DD")
    due_date: Optional[str] = Field(None, description="ISO format: YYYY-MM-DD")
    line_items: list[LineItem] = Field(min_length=1)  # at least 1 line item
    subtotal: float
    tax: Optional[float] = 0.0
    total_amount: float
    currency: str = "USD"


# ─── Support email ───────────────────────────────────────────

class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class SupportEmail(BaseModel):
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None
    subject: str
    issue_summary: str = Field(
        description="1-2 sentence summary of the problem"
    )
    category: str = Field(
        description="e.g. billing, technical, account, refund"
    )
    priority: Priority
    sentiment: str = Field(
        description="positive, neutral, frustrated, angry"
    )
    requires_human: bool
    suggested_action: str


# ─── Stripe payment ──────────────────────────────────────────

class PaymentStatus(str, Enum):
    succeeded = "succeeded"
    failed = "failed"
    pending = "pending"
    refunded = "refunded"


class StripePayment(BaseModel):
    event_id: str
    payment_intent_id: str
    customer_email: Optional[str] = None
    customer_name: Optional[str] = None
    amount: float = Field(
        description="Amount in major currency unit (dollars, not cents). Stripe sends amounts in cents — divide by 100. e.g. 502850 cents = 5028.50 dollars"
    )
    currency: str
    status: PaymentStatus
    description: Optional[str] = None
    created_at: str = Field(description="ISO format datetime")
    metadata: dict = Field(default_factory=dict)