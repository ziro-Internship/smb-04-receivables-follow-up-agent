
"""Example tools for searching synthetic receivables data."""

import json
from pathlib import Path

from langchain_core.tools import tool

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "sample.json"


def _load_data() -> dict:
    """Load JSON data safely. Return an empty dictionary on file errors."""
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


def _text(value) -> str:
    """Convert a value to searchable text safely."""
    return value.lower() if isinstance(value, str) else ""


@tool
def lookup_record(query: str) -> str:
    """Find customer records by name or city. Returns at most 5 matches."""
    q = query.strip().lower()

    if not q:
        return "[]"

    hits = [
        record
        for record in _records("customers")
        if q in _text(record.get("customer_name"))
        or q in _text(record.get("city"))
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

    hits = [
        invoice
        for invoice in _records("invoices")
        if q in _text(invoice.get("invoice_id"))
        or q in _text(invoice.get("customer_id"))
    ]

    return json.dumps(hits[:5], ensure_ascii=False)


@tool
def search_invoices(status: str) -> str:
    """Search invoices by payment status. Returns at most 5 matches."""
    q = status.strip().lower()

    if not q:
        return "[]"

    hits = [
        invoice
        for invoice in _records("invoices")
        if q == _text(invoice.get("status"))
    ]

    return json.dumps(hits[:5], ensure_ascii=False)
