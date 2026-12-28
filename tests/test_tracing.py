"""Day 15: unit tests for Langfuse tracing helpers and eval fixes."""

from langchain_core.messages import HumanMessage

from app.graph import build_graph
from app.llm import OfflineLLM
from app.tracing import (
    LocalTraceCollector,
    build_run_config,
    flush_langfuse,
    get_langfuse_callbacks,
    is_langfuse_enabled,
)


def test_langfuse_disabled_without_keys(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)

    assert not is_langfuse_enabled()
    assert get_langfuse_callbacks(session_id="s1") == []
    flush_langfuse()


def test_langfuse_ignores_placeholder_keys(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-...placeholder")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-...placeholder")

    assert not is_langfuse_enabled()
    assert get_langfuse_callbacks() == []


def test_langfuse_enabled_with_keys(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-test-key")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test-key")

    assert is_langfuse_enabled()


def test_build_run_config_includes_metadata_and_local_collector(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)

    collector = LocalTraceCollector(trace_name="unit-test")
    config = build_run_config(
        thread_id="thread-123",
        trace_name="unit-test",
        user_id="user-1",
        tags=["test"],
        extra_callbacks=[collector],
    )

    assert config["configurable"]["thread_id"] == "thread-123"
    assert config["run_name"] == "unit-test"
    assert config["metadata"]["langfuse_session_id"] == "thread-123"
    assert config["metadata"]["langfuse_user_id"] == "user-1"
    assert collector in config["callbacks"]


def test_local_trace_collector_records_tool_spans(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)

    collector = LocalTraceCollector(trace_name="trace-tool")
    config = build_run_config(
        thread_id="trace-t1",
        trace_name="trace-tool",
        extra_callbacks=[collector],
    )
    graph = build_graph(OfflineLLM())

    graph.invoke(
        {"messages": [HumanMessage(content="check ageing for INV002")]},
        config,
    )

    summary = collector.summary()
    assert summary["span_count"] > 0
    assert "compute_ageing" in summary["tool_spans"]
    assert summary["error_count"] == 0


def test_send_reminder_colon_syntax_requires_send_reminder_approval():
    graph = build_graph(OfflineLLM())
    out = graph.invoke(
        {"messages": [HumanMessage(content="send reminder: INV001")]},
        {"configurable": {"thread_id": "colon-reminder-1"}},
    )

    assert out["pending_action"] is not None
    assert out["pending_action"]["name"] == "send_reminder"


def test_offline_llm_routes_new_receivables_tools():
    llm = OfflineLLM().bind_tools(
        [
            type("T", (), {"name": name})()
            for name in (
                "get_outstanding_bills",
                "compute_ageing",
                "create_payment_link",
                "log_promise_to_pay",
            )
        ]
    )

    r1 = llm.invoke([HumanMessage(content="show outstanding bills")])
    assert r1.tool_calls[0]["name"] == "get_outstanding_bills"

    r2 = llm.invoke([HumanMessage(content="compute ageing report")])
    assert r2.tool_calls[0]["name"] == "compute_ageing"
    assert r2.tool_calls[0]["args"] == {}

    r3 = llm.invoke([HumanMessage(content="create payment link for INV001")])
    assert r3.tool_calls[0]["name"] == "create_payment_link"
    assert r3.tool_calls[0]["args"] == {"invoice_id": "INV001"}

    r4 = llm.invoke(
        [HumanMessage(content="log promise for INV001 on 2027-01-15")]
    )
    assert r4.tool_calls[0]["name"] == "log_promise_to_pay"
    assert r4.tool_calls[0]["args"] == {
        "invoice_id": "INV001",
        "promised_date": "2027-01-15",
    }
