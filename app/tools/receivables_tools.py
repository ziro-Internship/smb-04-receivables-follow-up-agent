
"""Receivables tools for messaging, payments, calendar, and documents."""

import json

from langchain_core.tools import tool

from app.tools.example_tool import DATA_FILE


def _load_data() -> dict:
    if not DATA_FILE.exists():
        return {}

    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@tool
def draft_reminder(invoice_id: str) -> str:
    """Draft a payment reminder for an invoice. Does not send messages."""
    data = _load_data()

    invoice = next(
        (
            item for item in data.get("invoices", [])
            if item["invoice_id"].lower() == invoice_id.strip().lower()
        ),
        None,
    )

    if not invoice:
        return "Invoice not found."

    outstanding = invoice["amount_inr"] - invoice["paid_amount_inr"]

    if outstanding <= 0:
        return "No reminder needed. This invoice is fully paid."

    customer = next(
        (
            item for item in data.get("customers", [])
            if item["customer_id"] == invoice["customer_id"]
        ),
        None,
    )

    if not customer:
        return "Customer not found."

    message = (
        f"Hello {customer['customer_name']}, "
        f"your invoice {invoice_id} has an outstanding balance of "
        f"INR {outstanding}. Please arrange the payment. Thank you."
    )

    return json.dumps(
        {
            "invoice_id": invoice_id,
            "customer_name": customer["customer_name"],
            "email": customer["email"],
            "message": message,
            "status": "draft",
        },
        ensure_ascii=False,
    )


@tool
def lookup_payment(query: str) -> str:
    """Find payment TRANSACTION records by payment ID or invoice ID.
Use ONLY when the user asks for actual payment transaction details.
Do NOT use this tool to check whether an invoice is paid or unpaid.
For invoice status and outstanding balance, use lookup_invoice instead."""
    q = query.strip().lower()

    if not q:
        return "[]"

    data = _load_data()

    hits = [
        payment
        for payment in data.get("payments", [])
        if q in payment["payment_id"].lower()
        or q in payment["invoice_id"].lower()
    ]

    return json.dumps(hits[:5], ensure_ascii=False)


@tool
def search_payment_promises(query: str) -> str:
    """Find payment promises by promise ID, invoice ID, status, or date."""
    q = query.strip().lower()

    if not q:
        return "[]"

    data = _load_data()

    hits = [
        promise
        for promise in data.get("payment_promises", [])
        if q in promise["promise_id"].lower()
        or q in promise["invoice_id"].lower()
        or q in promise["promise_status"].lower()
        or q in promise["promised_date"].lower()
    ]

    return json.dumps(hits[:5], ensure_ascii=False)


@tool
def get_invoice_document(invoice_id: str) -> str:
    """Retrieve an invoice with its related customer details."""
    data = _load_data()

    invoice = next(
        (
            item for item in data.get("invoices", [])
            if item["invoice_id"].lower() == invoice_id.strip().lower()
        ),
        None,
    )

    if not invoice:
        return "Invoice not found."

    customer = next(
        (
            item for item in data.get("customers", [])
            if item["customer_id"] == invoice["customer_id"]
        ),
        None,
    )

    return json.dumps(
        {
            "invoice": invoice,
            "customer": customer,
        },
        ensure_ascii=False,
    )

from datetime import date


@tool
def get_outstanding_bills() -> str:
    """Get all invoices that still have an outstanding balance."""
    data = _load_data()
    bills = []

    for invoice in data.get("invoices", []):
        outstanding = invoice["amount_inr"] - invoice["paid_amount_inr"]

        if outstanding > 0:
            bills.append(
                {
                    **invoice,
                    "outstanding_amount_inr": outstanding,
                }
            )

    return json.dumps(bills, ensure_ascii=False)


@tool
def compute_ageing(invoice_id: str) -> str:
    """Calculate how many days an outstanding invoice is overdue."""
    data = _load_data()

    invoice = next(
        (
            item
            for item in data.get("invoices", [])
            if item["invoice_id"].lower() == invoice_id.strip().lower()
        ),
        None,
    )

    if not invoice:
        return "Invoice not found."

    outstanding = invoice["amount_inr"] - invoice["paid_amount_inr"]

    if outstanding <= 0:
        return json.dumps(
            {
                "invoice_id": invoice["invoice_id"],
                "outstanding_amount_inr": 0,
                "days_overdue": 0,
                "ageing_status": "Paid",
            }
        )

    due_date = date.fromisoformat(invoice["due_date"])
    days_overdue = max((date.today() - due_date).days, 0)

    return json.dumps(
        {
            "invoice_id": invoice["invoice_id"],
            "outstanding_amount_inr": outstanding,
            "days_overdue": days_overdue,
            "ageing_status": (
                "Overdue" if days_overdue > 0 else "Not yet overdue"
            ),
        }
    )


@tool
def send_reminder(invoice_id: str) -> str:
    """Process a demo reminder after human approval."""
    data = _load_data()

    invoice = next(
        (
            item
            for item in data.get("invoices", [])
            if item["invoice_id"].lower() == invoice_id.strip().lower()
        ),
        None,
    )

    if not invoice:
        return "Invoice not found."

    outstanding = invoice["amount_inr"] - invoice["paid_amount_inr"]

    if outstanding <= 0:
        return "No reminder needed. This invoice is fully paid."

    customer = next(
        (
            item
            for item in data.get("customers", [])
            if item["customer_id"] == invoice["customer_id"]
        ),
        None,
    )

    if not customer:
        return "Customer not found."

    return json.dumps(
        {
            "invoice_id": invoice["invoice_id"],
            "customer_name": customer["customer_name"],
            "email": customer["email"],
            "outstanding_amount_inr": outstanding,
            "status": "approved_demo_reminder_processed",
            "message": (
                f"Hello {customer['customer_name']}, your invoice "
                f"{invoice['invoice_id']} has an outstanding balance of "
                f"INR {outstanding}. Please arrange payment. Thank you."
            ),
        },
        ensure_ascii=False,
    )
