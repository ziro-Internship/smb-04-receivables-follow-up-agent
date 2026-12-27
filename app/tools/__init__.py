
"""Your agent's tools (Days 6-7 and receivables tools)."""

from app.tools.example_tool import (
    lookup_invoice,
    lookup_record,
    search_invoices,
    send_message,
)
from app.tools.receivables_tools import (
    compute_ageing,
    create_payment_link,
    draft_reminder,
    get_invoice_document,
    get_outstanding_bills,
    log_promise_to_pay,
    lookup_payment,
    search_payment_promises,
    send_reminder,
)

TOOLS = [
    lookup_record,
    send_message,
    lookup_invoice,
    search_invoices,
    draft_reminder,
    lookup_payment,
    search_payment_promises,
    log_promise_to_pay,
    create_payment_link,
    get_invoice_document,
    get_outstanding_bills,
    compute_ageing,
    send_reminder,
]

NEEDS_APPROVAL = {"send_message", "send_reminder"}