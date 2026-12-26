
import json

import app.tools.example_tool as example_tools
import app.tools.receivables_tools as receivables_tools

from app.tools.example_tool import (
    DATA_FILE,
    lookup_invoice,
    lookup_record,
    search_invoices,
    send_message,
)
from app.tools.receivables_tools import (
    compute_ageing,
    draft_reminder,
    get_invoice_document,
    get_outstanding_bills,
    lookup_payment,
    search_payment_promises,
    send_reminder,
)


# Day 6 tests

def test_lookup_finds_by_city():
    hits = json.loads(lookup_record.invoke({"query": "Hyderabad"}))
    assert hits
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


# Day 7 tests

def test_draft_reminder_for_unpaid_invoice():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    invoice = next(
        item for item in data["invoices"]
        if item["amount_inr"] > item["paid_amount_inr"]
    )

    result = json.loads(
        draft_reminder.invoke({"invoice_id": invoice["invoice_id"]})
    )

    assert result["status"] == "draft"
    assert result["invoice_id"] == invoice["invoice_id"]
    assert result["message"]


def test_lookup_payment():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    payment_id = data["payments"][0]["payment_id"]

    hits = json.loads(lookup_payment.invoke({"query": payment_id}))

    assert hits
    assert any(p["payment_id"] == payment_id for p in hits)


def test_search_payment_promises():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    promise_id = data["payment_promises"][0]["promise_id"]

    hits = json.loads(
        search_payment_promises.invoke({"query": promise_id})
    )

    assert hits
    assert any(p["promise_id"] == promise_id for p in hits)


def test_get_invoice_document():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    invoice_id = data["invoices"][0]["invoice_id"]

    result = json.loads(
        get_invoice_document.invoke({"invoice_id": invoice_id})
    )

    assert result["invoice"]["invoice_id"] == invoice_id
    assert result["customer"] is not None


def test_new_tools_empty_queries():
    assert lookup_payment.invoke({"query": " "}) == "[]"
    assert search_payment_promises.invoke({"query": " "}) == "[]"


# Additional Day 7 receivables tool tests

def test_get_outstanding_bills():
    bills = json.loads(get_outstanding_bills.invoke({}))

    assert bills
    assert all(
        bill["amount_inr"] > bill["paid_amount_inr"]
        for bill in bills
    )
    assert all("outstanding_amount_inr" in bill for bill in bills)


def test_compute_ageing():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    invoice = next(
        item for item in data["invoices"]
        if item["amount_inr"] > item["paid_amount_inr"]
    )

    result = json.loads(
        compute_ageing.invoke({"invoice_id": invoice["invoice_id"]})
    )

    assert result["invoice_id"] == invoice["invoice_id"]
    assert result["outstanding_amount_inr"] > 0
    assert result["days_overdue"] >= 0
    assert result["ageing_status"] in ("Overdue", "Not yet overdue")


def test_send_reminder_demo():
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    invoice = next(
        item for item in data["invoices"]
        if item["amount_inr"] > item["paid_amount_inr"]
    )

    result = json.loads(
        send_reminder.invoke({"invoice_id": invoice["invoice_id"]})
    )

    assert result["invoice_id"] == invoice["invoice_id"]
    assert result["status"] == "approved_demo_reminder_processed"
    assert result["message"]


# Day 13: Error handling and edge-case tests

def test_example_tool_handles_corrupted_json(tmp_path, monkeypatch):
    bad_file = tmp_path / "broken.json"
    bad_file.write_text("{invalid json", encoding="utf-8")

    monkeypatch.setattr(example_tools, "DATA_FILE", bad_file)

    assert example_tools.lookup_record.invoke(
        {"query": "Hyderabad"}
    ) == "[]"


def test_example_tool_handles_non_dictionary_json(tmp_path, monkeypatch):
    bad_file = tmp_path / "wrong_format.json"
    bad_file.write_text("[]", encoding="utf-8")

    monkeypatch.setattr(example_tools, "DATA_FILE", bad_file)

    assert example_tools.lookup_record.invoke(
        {"query": "Hyderabad"}
    ) == "[]"


def test_receivables_tool_handles_corrupted_json(tmp_path, monkeypatch):
    bad_file = tmp_path / "broken.json"
    bad_file.write_text("{invalid json", encoding="utf-8")

    monkeypatch.setattr(receivables_tools, "DATA_FILE", bad_file)

    assert receivables_tools.lookup_payment.invoke(
        {"query": "PAY001"}
    ) == "[]"


def test_compute_ageing_handles_invalid_amount(tmp_path, monkeypatch):
    data_file = tmp_path / "sample.json"
    data_file.write_text(
        json.dumps({
            "invoices": [{
                "invoice_id": "INV999",
                "amount_inr": "invalid",
                "paid_amount_inr": 100,
            }]
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(receivables_tools, "DATA_FILE", data_file)

    result = receivables_tools.compute_ageing.invoke(
        {"invoice_id": "INV999"}
    )

    assert result == "Invoice contains invalid amount data."


def test_compute_ageing_handles_invalid_due_date(tmp_path, monkeypatch):
    data_file = tmp_path / "sample.json"
    data_file.write_text(
        json.dumps({
            "invoices": [{
                "invoice_id": "INV998",
                "amount_inr": 1000,
                "paid_amount_inr": 0,
                "due_date": "not-a-date",
            }]
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(receivables_tools, "DATA_FILE", data_file)

    result = receivables_tools.compute_ageing.invoke(
        {"invoice_id": "INV998"}
    )

    assert result == "Invoice contains an invalid due date."


def test_receivables_tool_handles_missing_invoice():
    result = receivables_tools.draft_reminder.invoke(
        {"invoice_id": "DOES_NOT_EXIST"}
    )

    assert result == "Invoice not found."


def test_get_outstanding_bills_handles_incomplete_records(
    tmp_path, monkeypatch
):
    data_file = tmp_path / "sample.json"
    data_file.write_text(
        json.dumps({
            "invoices": [
                {"invoice_id": "INV001"},
                {
                    "invoice_id": "INV002",
                    "amount_inr": 1000,
                    "paid_amount_inr": 200,
                },
            ]
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(receivables_tools, "DATA_FILE", data_file)

    result = json.loads(
        receivables_tools.get_outstanding_bills.invoke({})
    )

    assert len(result) == 1
    assert result[0]["invoice_id"] == "INV002"
    assert result[0]["outstanding_amount_inr"] == 800


def test_draft_reminder_handles_missing_customer(tmp_path, monkeypatch):
    data_file = tmp_path / "sample.json"
    data_file.write_text(
        json.dumps({
            "invoices": [{
                "invoice_id": "INV003",
                "customer_id": "C999",
                "amount_inr": 1000,
                "paid_amount_inr": 0,
            }],
            "customers": [],
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(receivables_tools, "DATA_FILE", data_file)

    result = receivables_tools.draft_reminder.invoke(
        {"invoice_id": "INV003"}
    )

    assert result == "Customer not found."
