"""Your agent's tools (Days 6-7)."""

from app.tools.example_tool import (
    lookup_invoice,
    lookup_record,
    search_invoices,
    send_message,
)

TOOLS = [
    lookup_record,
    send_message,
    lookup_invoice,
    search_invoices,
]

NEEDS_APPROVAL = {"send_message"}
