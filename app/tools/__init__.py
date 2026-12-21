
"""Your agent's tools (Days 6-7)."""

from app.tools.example_tool import (
    lookup_invoice,
    lookup_record,
    search_invoices,
    send_message,
)
from app.tools.receivables_tools import (
    draft_reminder,
    get_invoice_document,
    lookup_payment,
    search_payment_promises,
)

TOOLS = [
    lookup_record,
    send_message,
    lookup_invoice,
    search_invoices,
    draft_reminder,
    lookup_payment,
    search_payment_promises,
    get_invoice_document,
]

NEEDS_APPROVAL = {"send_message"}