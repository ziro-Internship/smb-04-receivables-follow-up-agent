"""Structured response schemas for the receivables agent."""

from typing import Literal

from pydantic import BaseModel, Field


class AgentResponse(BaseModel):
    """A validated response from the receivables assistant."""

    response: str = Field(description="A short answer for the user.")
    action: Literal[
        "none",
        "lookup_invoice",
        "search_invoices",
        "lookup_payment",
        "search_payment_promises",
        "get_invoice_document",
        "draft_reminder",
        "send_message",
    ] = Field(description="The action selected by the assistant.")
    requires_approval: bool = Field(
        description="Whether human approval is required before the action."
    )
