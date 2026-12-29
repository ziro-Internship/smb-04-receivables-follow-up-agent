"""Day 17: client adoption and zero-code second-client swap tests."""

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

from app.api import app
from app.config import (
    DEFAULT_NEEDS_APPROVAL,
    format_client_context,
    get_needs_approval,
    load_client_config,
)
from app.graph import build_graph
from app.llm import OfflineLLM


def test_default_client_config_loads_primary_client(monkeypatch):
    monkeypatch.delenv("CLIENT_CONFIG_PATH", raising=False)
    config = load_client_config()

    assert config["client_name"] == "Sri Lakshmi Agro Distributors"
    assert config["city"] == "Hyderabad"
    assert config["currency"] == "INR"
    assert config["channels"]["primary"] == "whatsapp"
    assert config["reminder_tone"] == "polite"
    assert get_needs_approval(config) == {"send_message", "send_reminder"}


def test_swap_env_var_switches_to_second_client(monkeypatch):
    monkeypatch.setenv("CLIENT_CONFIG_PATH", "config/client_second.yaml")
    config = load_client_config()

    assert config["client_name"] == "Deccan Electricals Wholesale"
    assert config["city"] == "Pune"
    assert config["channels"]["primary"] == "email"
    assert config["reminder_tone"] == "formal"
    assert config["credit_terms"]["default_days"] == 45
    assert get_needs_approval(config) == {
        "send_message",
        "send_reminder",
        "create_payment_link",
    }

    context = format_client_context(config)
    assert "Deccan Electricals Wholesale" in context
    assert "Pune" in context
    assert "Meera Deshmukh" in context
    assert "create_payment_link" in context


def test_graph_approval_policy_swaps_with_client_config(monkeypatch):
    # Client 1: payment link runs immediately without approval.
    monkeypatch.delenv("CLIENT_CONFIG_PATH", raising=False)
    graph_client_1 = build_graph(llm=OfflineLLM())
    out_1 = graph_client_1.invoke(
        {"messages": [HumanMessage(content="create payment link for INV001")]},
        {"configurable": {"thread_id": "swap-c1"}},
    )
    assert out_1.get("pending_action") is None
    assert "payments.example.test" in str(out_1["messages"][-1].content)

    # Client 2: same code, swapped YAML -> payment link pauses for approval.
    monkeypatch.setenv("CLIENT_CONFIG_PATH", "config/client_second.yaml")
    graph_client_2 = build_graph(llm=OfflineLLM())
    config_2 = {"configurable": {"thread_id": "swap-c2"}}
    out_2 = graph_client_2.invoke(
        {"messages": [HumanMessage(content="create payment link for INV001")]},
        config_2,
    )
    assert out_2["pending_action"] is not None
    assert out_2["pending_action"]["name"] == "create_payment_link"

    # Approving resumes and executes the tool for Client 2.
    graph_client_2.update_state(config_2, {"approved": True}, as_node="agent")
    out_2_after = graph_client_2.invoke(None, config_2)
    assert out_2_after.get("pending_action") is None
    assert "payments.example.test" in str(out_2_after["messages"][-1].content)


def test_api_client_endpoint_reflects_swapped_client(monkeypatch):
    client = TestClient(app)

    monkeypatch.delenv("CLIENT_CONFIG_PATH", raising=False)
    r1 = client.get("/client")
    assert r1.status_code == 200
    assert r1.json()["client_name"] == "Sri Lakshmi Agro Distributors"
    assert r1.json()["city"] == "Hyderabad"

    monkeypatch.setenv("CLIENT_CONFIG_PATH", "config/client_second.yaml")
    r2 = client.get("/client")
    assert r2.status_code == 200
    assert r2.json()["client_name"] == "Deccan Electricals Wholesale"
    assert r2.json()["city"] == "Pune"
    assert "create_payment_link" in r2.json()["needs_approval"]


def test_missing_or_minimal_config_falls_back_safely(tmp_path):
    missing = load_client_config(tmp_path / "does-not-exist.yaml")
    assert missing["client_name"] == "Demo Client"
    assert get_needs_approval(missing) == set(DEFAULT_NEEDS_APPROVAL)

    minimal_file = tmp_path / "minimal.yaml"
    minimal_file.write_text(
        "client_name: Minimal Trader\ncity: Vijayawada\n",
        encoding="utf-8",
    )
    minimal = load_client_config(minimal_file)
    assert minimal["client_name"] == "Minimal Trader"
    assert minimal["city"] == "Vijayawada"
    assert get_needs_approval(minimal) == set(DEFAULT_NEEDS_APPROVAL)
