
"""Receivables tools for payments, reminders, ageing, and documents."""

import json
from datetime import date

from langchain_core.tools import tool

from app.tools.example_tool import DATA_FILE


def _load_data() -> dict:
    """Load receivables data safely."""
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}

    return data if isinstance(data, dict) else {}


def _records(section: str) -> list[dict]:
    """Return valid dictionary records from a data section."""
    records = _load_data().get(section, [])

    if not isinstance(records, list):
        return []

    return [record for record in records if isinstance(record, dict)]


def _find_invoice(invoice_id: str):
    """Find an invoice without failing on incomplete records."""
    if not isinstance(invoice_id, str) or not invoice_id.strip():
        return None

    target = invoice_id.strip().lower()

    return next(
        (
            item for item in _records("invoices")
            if isinstance(item.get("invoice_id"), str)
            and item["invoice_id"].lower() == target
        ),
        None,
    )


def _amount(value):
    """Return a valid non-negative amount, or None."""
    if isinstance(value, bool):
        return None

    try:
        amount = float(value)
    except (TypeError, ValueError):
        return None

    if amount < 0:
        return None

    return amount


def _outstanding(invoice):
    """Calculate outstanding amount safely."""
    total = _amount(invoice.get("amount_inr"))
    paid = _amount(invoice.get("paid_amount_inr"))

    if total is None or paid is None:
        return None

    return total - paid


def _find_customer(invoice):
    """Find the customer associated with an invoice."""
    customer_id = invoice.get("customer_id")

    if not isinstance(customer_id, str):
        return None

    return next(
        (
            item for item in _records("customers")
            if item.get("customer_id") == customer_id
        ),
        None,
    )


@tool
def draft_reminder(invoice_id: str) -> str:
    """Draft a payment reminder for an invoice. Does not send messages."""
    invoice = _find_invoice(invoice_id)

    if not invoice:
        return "Invoice not found."

    outstanding = _outstanding(invoice)

    if outstanding is None:
        return "Invoice contains invalid amount data."

    if outstanding <= 0:
        return "No reminder needed. This invoice is fully paid."

    customer = _find_customer(invoice)

    if not customer:
        return "Customer not found."

    customer_name = customer.get("customer_name")
    email = customer.get("email")

    if not isinstance(customer_name, str) or not isinstance(email, str):
        return "Customer details are incomplete."

    message = (
        f"Hello {customer_name}, "
        f"your invoice {invoice['invoice_id']} has an outstanding balance of "
        f"INR {outstanding:g}. Please arrange the payment. Thank you."
    )

    return json.dumps(
        {
            "invoice_id": invoice["invoice_id"],
            "customer_name": customer_name,
            "email": email,
            "message": message,
            "status": "draft",
        },
        ensure_ascii=False,
    )


@tool
def lookup_payment(query: str) -> str:
    """Find payment transactions by payment ID or invoice ID."""
    q = query.strip().lower()

    if not q:
        return "[]"

    hits = [
        payment
        for payment in _records("payments")
        if q in str(payment.get("payment_id", "")).lower()
        or q in str(payment.get("invoice_id", "")).lower()
    ]

    return json.dumps(hits[:5], ensure_ascii=False)


@tool
def search_payment_promises(query: str) -> str:
    """Find payment promises by promise ID, invoice ID, status, or date."""
    q = query.strip().lower()

    if not q:
        return "[]"

    hits = [
        promise
        for promise in _records("payment_promises")
        if any(
            q in str(promise.get(field, "")).lower()
            for field in (
                "promise_id",
                "invoice_id",
                "promise_status",
                "promised_date",
            )
        )
    ]

    return json.dumps(hits[:5], ensure_ascii=False)


@tool
def get_invoice_document(invoice_id: str) -> str:
    """Retrieve an invoice with its related customer details."""
    invoice = _find_invoice(invoice_id)

    if not invoice:
        return "Invoice not found."

    customer = _find_customer(invoice)

    return json.dumps(
        {
            "invoice": invoice,
            "customer": customer,
        },
        ensure_ascii=False,
    )


@tool
def get_outstanding_bills() -> str:
    """Get all invoices that still have an outstanding balance."""
    bills = []

    for invoice in _records("invoices"):
        outstanding = _outstanding(invoice)

        if outstanding is not None and outstanding > 0:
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
    invoice = _find_invoice(invoice_id)

    if not invoice:
        return "Invoice not found."

    outstanding = _outstanding(invoice)

    if outstanding is None:
        return "Invoice contains invalid amount data."

    if outstanding <= 0:
        return json.dumps(
            {
                "invoice_id": invoice["invoice_id"],
                "outstanding_amount_inr": 0,
                "days_overdue": 0,
                "ageing_status": "Paid",
            }
        )

    due_date_value = invoice.get("due_date")

    try:
        if not isinstance(due_date_value, str):
            raise TypeError("Missing or invalid due date")

        due_date = date.fromisoformat(due_date_value)

    except (TypeError, ValueError):
        return "Invoice contains an invalid due date."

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
    invoice = _find_invoice(invoice_id)

    if not invoice:
        return "Invoice not found."

    outstanding = _outstanding(invoice)

    if outstanding is None:
        return "Invoice contains invalid amount data."

    if outstanding <= 0:
        return "No reminder needed. This invoice is fully paid."

    customer = _find_customer(invoice)

    if not customer:
        return "Customer not found."

    customer_name = customer.get("customer_name")
    email = customer.get("email")

    if not isinstance(customer_name, str) or not isinstance(email, str):
        return "Customer details are incomplete."

    return json.dumps(
        {
            "invoice_id": invoice["invoice_id"],
            "customer_name": customer_name,
            "email": email,
            "outstanding_amount_inr": outstanding,
            "status": "approved_demo_reminder_processed",
            "message": (
                f"Hello {customer_name}, your invoice "
                f"{invoice['invoice_id']} has an outstanding balance of "
                f"INR {outstanding:g}. Please arrange payment. Thank you."
            ),
        },
        ensure_ascii=False,
    )
