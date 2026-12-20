import json

from app.tools.example_tool import (
    lookup_invoice,
    lookup_record,
    search_invoices,
    send_message,
)


def test_lookup_finds_by_city():
    hits = json.loads(lookup_record.invoke({"query": "Hyderabad"}))
    assert hits, "expected at least one record in Hyderabad"
    assert all(h["city"] == "Hyderabad" for h in hits)
    assert len(hits) <= 5


def test_lookup_empty_query_returns_nothing():
    assert lookup_record.invoke({"query": "  "}) == "[]"


def test_send_message_is_demo_only():
    assert "(demo)" in send_message.invoke({"to": "Ravi", "text": "hello"})


def test_lookup_invoice_by_customer_id():
    hits = json.loads(lookup_invoice.invoke({"query": "C030"}))
    assert hits
    assert all(invoice["customer_id"] == "C030" for invoice in hits)
    assert len(hits) <= 5


def test_lookup_invoice_empty_query():
    assert lookup_invoice.invoke({"query": "  "}) == "[]"


def test_search_invoices_by_status():
    hits = json.loads(search_invoices.invoke({"status": "paid"}))
    assert hits
    assert all(invoice["status"].lower() == "paid" for invoice in hits)
    assert len(hits) <= 5


def test_search_invoices_empty_status():
    assert search_invoices.invoke({"status": "  "}) == "[]"