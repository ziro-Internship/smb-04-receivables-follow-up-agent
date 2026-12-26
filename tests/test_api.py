
from fastapi.testclient import TestClient

import app.api as api
from app.api import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"ok": True}


def test_chat_and_approve():
    r = client.post(
        "/chat",
        json={
            "thread_id": "api1",
            "message": "send Asha: meeting at 5",
        },
    ).json()

    assert r["pending_action"]["name"] == "send_message"

    r = client.post(
        "/approve",
        json={"thread_id": "api1", "approve": True},
    ).json()

    assert "(demo) message to Asha" in r["reply"]


def test_approve_without_pending_action():
    r = client.post(
        "/approve",
        json={"thread_id": "api_no_pending", "approve": True},
    )

    assert r.status_code == 400
    assert r.json()["detail"] == "No action is waiting for approval."


def test_reject_pending_action():
    client.post(
        "/chat",
        json={
            "thread_id": "api_reject",
            "message": "send Ravi: order ready",
        },
    )

    r = client.post(
        "/approve",
        json={"thread_id": "api_reject", "approve": False},
    )

    assert r.status_code == 200
    assert r.json()["reply"] == "Okay, I won't do that."
    assert r.json()["pending_action"] is None


# Day 13: API input validation tests

def test_chat_rejects_empty_thread_id():
    r = client.post(
        "/chat",
        json={"thread_id": "", "message": "Hello"},
    )
    assert r.status_code == 422


def test_chat_rejects_empty_message():
    r = client.post(
        "/chat",
        json={"thread_id": "api_empty", "message": ""},
    )
    assert r.status_code == 422


def test_chat_rejects_missing_message():
    r = client.post(
        "/chat",
        json={"thread_id": "api_missing"},
    )
    assert r.status_code == 422


def test_approve_rejects_invalid_boolean():
    r = client.post(
        "/approve",
        json={"thread_id": "api_invalid", "approve": "invalid"},
    )
    assert r.status_code == 422


def test_approve_rejects_missing_approve_field():
    r = client.post(
        "/approve",
        json={"thread_id": "api_missing_approve"},
    )
    assert r.status_code == 422


# Day 13: API error handling tests

def test_chat_handles_backend_failure(monkeypatch):
    def failing_invoke(*args, **kwargs):
        raise RuntimeError("Internal test error")

    monkeypatch.setattr(api.graph, "invoke", failing_invoke)

    r = client.post(
        "/chat",
        json={
            "thread_id": "api_failure",
            "message": "hello",
        },
    )

    assert r.status_code == 503
    assert r.json()["detail"] == (
        "The assistant is temporarily unavailable. Please try again."
    )


def test_approve_handles_backend_failure(monkeypatch):
    def failing_get_state(*args, **kwargs):
        raise RuntimeError("Internal test error")

    monkeypatch.setattr(api.graph, "get_state", failing_get_state)

    r = client.post(
        "/approve",
        json={
            "thread_id": "api_approve_failure",
            "approve": True,
        },
    )

    assert r.status_code == 503
    assert r.json()["detail"] == (
        "The approval request could not be completed. Please try again."
    )
