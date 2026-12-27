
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


def _save_data(data: dict) -> bool:
    """Save receivables data safely."""
    try:
        DATA_FILE.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return True
    except OSError:
        return False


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
            item
            for item in _records("invoices")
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
            item
            for item in _records("customers")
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
    if not isinstance(query, str):
        return "[]"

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
    if not isinstance(query, str):
        return "[]"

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
def compute_ageing(invoice_id: str = "") -> str:
    """Calculate one invoice's ageing or group all outstanding invoices."""
    today = date.today()

    if invoice_id and invoice_id.strip():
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
                    "ageing_bucket": "Paid",
                }
            )

        due_date_value = invoice.get("due_date")

        try:
            if not isinstance(due_date_value, str):
                raise TypeError

            due_date = date.fromisoformat(due_date_value)
        except ValueError:
            return "Invoice contains an invalid due date."

        if due_date > today:
            days_overdue = 0
            ageing_status = "Not yet overdue"
            ageing_bucket = "Not yet overdue"
        else:
            days_overdue = (today - due_date).days
            ageing_status = (
                "Overdue" if days_overdue > 0 else "Not yet overdue"
            )

            if days_overdue <= 30:
                ageing_bucket = "0-30 days"
            elif days_overdue <= 60:
                ageing_bucket = "31-60 days"
            elif days_overdue <= 90:
                ageing_bucket = "61-90 days"
            else:
                ageing_bucket = "Above 90 days"

        return json.dumps(
            {
                "invoice_id": invoice["invoice_id"],
                "outstanding_amount_inr": outstanding,
                "days_overdue": days_overdue,
                "ageing_status": ageing_status,
                "ageing_bucket": ageing_bucket,
            }
        )

    bucket_names = [
        "0-30 days",
        "31-60 days",
        "61-90 days",
        "Above 90 days",
        "Not yet overdue",
    ]

    groups = {name: [] for name in bucket_names}
    errors = []

    for invoice in _records("invoices"):
        outstanding = _outstanding(invoice)

        if outstanding is None:
            errors.append(
                {
                    "invoice_id": invoice.get("invoice_id"),
                    "error": "Invalid amount data",
                }
            )
            continue

        if outstanding <= 0:
            continue

        due_date_value = invoice.get("due_date")

        try:
            if not isinstance(due_date_value, str):
                raise TypeError

            due_date = date.fromisoformat(due_date_value)
        except ValueError:
            errors.append(
                {
                    "invoice_id": invoice.get("invoice_id"),
                    "error": "Invalid due date",
                }
            )
            continue

        if due_date > today:
            days_overdue = 0
            bucket = "Not yet overdue"
        else:
            days_overdue = (today - due_date).days

            if days_overdue <= 30:
                bucket = "0-30 days"
            elif days_overdue <= 60:
                bucket = "31-60 days"
            elif days_overdue <= 90:
                bucket = "61-90 days"
            else:
                bucket = "Above 90 days"

        groups[bucket].append(
            {
                "invoice_id": invoice.get("invoice_id"),
                "outstanding_amount_inr": outstanding,
                "days_overdue": days_overdue,
            }
        )

    summary = {
        bucket: {
            "invoice_count": len(invoices),
            "total_outstanding_inr": sum(
                item["outstanding_amount_inr"] for item in invoices
            ),
            "invoices": invoices,
        }
        for bucket, invoices in groups.items()
    }

    return json.dumps(
        {
            "ageing_groups": summary,
            "total_outstanding_invoices": sum(
                len(invoices) for invoices in groups.values()
            ),
            "errors": errors,
        },
        ensure_ascii=False,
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

@tool
def log_promise_to_pay(
    invoice_id: str,
    promised_date: str,
    note: str = "",
) -> str:
    """Record a customer's promised payment date for an invoice."""
    invoice = _find_invoice(invoice_id)

    if not invoice:
        return "Invoice not found."

    outstanding = _outstanding(invoice)

    if outstanding is None:
        return "Invoice contains invalid amount data."

    if outstanding <= 0:
        return "This invoice is already fully paid."

    try:
        if not isinstance(promised_date, str):
            raise TypeError

        promise_date = date.fromisoformat(promised_date)
    except (TypeError, ValueError):
        return "Invalid promised date. Use YYYY-MM-DD format."

    if promise_date < date.today():
        return "Promised date cannot be in the past."

    data = _load_data()

    promises = data.get("payment_promises", [])

    if not isinstance(promises, list):
        return "Payment promise data is invalid."

    existing_ids = {
        str(item.get("promise_id", ""))
        for item in promises
        if isinstance(item, dict)
    }

    number = 1
    while f"PR{number:03d}" in existing_ids:
        number += 1

    promise = {
        "promise_id": f"PR{number:03d}",
        "invoice_id": invoice["invoice_id"],
        "customer_id": invoice.get("customer_id"),
        "promised_date": promise_date.isoformat(),
        "promise_status": "pending",
        "note": note.strip() if isinstance(note, str) else "",
    }

    promises.append(promise)
    data["payment_promises"] = promises

    if not _save_data(data):
        return "Could not save the payment promise."

    return json.dumps(
        {
            "message": "Payment promise recorded successfully.",
            "promise": promise,
        },
        ensure_ascii=False,
    )

@tool
def create_payment_link(invoice_id: str) -> str:
    """Generate a demo payment link for an invoice's exact outstanding amount."""
    invoice = _find_invoice(invoice_id)

    if not invoice:
        return "Invoice not found."

    outstanding = _outstanding(invoice)

    if outstanding is None:
        return "Invoice contains invalid amount data."

    if outstanding <= 0:
        return "This invoice is already fully paid. No payment link is needed."

    return json.dumps(
        {
            "invoice_id": invoice["invoice_id"],
            "outstanding_amount_inr": outstanding,
            "status": "demo_link_created",
            "payment_url": (
                f"https://payments.example.test/pay/{invoice['invoice_id']}"
                f"?amount={outstanding:.2f}"
            ),
            "message": (
                "Demo payment link generated successfully. "
                "This is a test URL and cannot process real payments."
            ),
        },
        ensure_ascii=False,
    )
