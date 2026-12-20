"""Example tools for searching synthetic receivables data."""

import json
from pathlib import Path

from langchain_core.tools import tool

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "sample.json"


def _records() -> list[dict]:
    if not DATA_FILE.exists():
        return []

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return data.get("customers", [])


@tool
def lookup_record(query: str) -> str:
    """Find customer records by name or city. Returns at most 5 matches as JSON."""
    q = query.strip().lower()
    if not q:
        return "[]"

    hits = [
        record
        for record in _records()
        if q in record.get("customer_name", "").lower()
        or q in record.get("city", "").lower()
    ]

    return json.dumps(hits[:5], ensure_ascii=False)


@tool
def send_message(to: str, text: str) -> str:
    """Send a message to a person. Needs human approval before it runs."""
    return f"(demo) message to {to}: {text}"
@tool
def lookup_invoice(query: str) -> str:
    """Find invoices by invoice ID or customer ID. Returns at most 5 matches."""
    q = query.strip().lower()
    if not q:
        return "[]"

    if not DATA_FILE.exists():
        return "[]"

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    invoices = data.get("invoices", [])

    hits = [
        invoice
        for invoice in invoices
        if q in invoice.get("invoice_id", "").lower()
        or q in invoice.get("customer_id", "").lower()
    ]

    return json.dumps(hits[:5], ensure_ascii=False)


@tool
def search_invoices(status: str) -> str:
    """Search invoices by payment status. Returns at most 5 matches."""
    q = status.strip().lower()
    if not q:
        return "[]"

    if not DATA_FILE.exists():
        return "[]"

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    invoices = data.get("invoices", [])

    hits = [
        invoice
        for invoice in invoices
        if q == invoice.get("status", "").lower()
    ]

    return json.dumps(hits[:5], ensure_ascii=False)