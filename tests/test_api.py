
from fastapi.testclient import TestClient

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