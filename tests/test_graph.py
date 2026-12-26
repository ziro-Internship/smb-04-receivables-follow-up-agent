
import pytest
from langchain_core.messages import AIMessage, HumanMessage

from app.graph import build_graph
from app.llm import OfflineLLM


def run(graph, thread, text):
    return graph.invoke(
        {"messages": [HumanMessage(content=text)]},
        {"configurable": {"thread_id": thread}},
    )


def test_lookup_runs_end_to_end():
    out = run(build_graph(OfflineLLM()), "t1", "find Hyderabad")
    assert "Here is what I found" in out["messages"][-1].content
    assert not out.get("pending_action")


def test_risky_tool_waits_for_approval():
    graph = build_graph(OfflineLLM())
    out = run(graph, "t2", "send Ravi: your order is ready")
    assert out["pending_action"]["name"] == "send_message"

    config = {"configurable": {"thread_id": "t2"}}
    graph.update_state(config, {"approved": True}, as_node="agent")
    out = graph.invoke(None, config)
    assert not out.get("pending_action")
    assert "(demo) message to Ravi" in out["messages"][-1].content


def test_plain_question_gets_an_answer():
    out = run(build_graph(OfflineLLM()), "t3", "hello")
    assert out["messages"][-1].content


def test_send_reminder_requires_approval():
    graph = build_graph(OfflineLLM())
    out = run(graph, "t4", "send reminder for invoice INV001")

    assert out["pending_action"] is not None
    assert out["pending_action"]["name"] == "send_reminder"


# Day 13: Graph edge-case tests

def test_empty_message_gets_helpful_response():
    out = run(build_graph(OfflineLLM()), "t5", "")

    assert out["messages"][-1].content == (
        "Please enter a message so I can help you."
    )


def test_whitespace_message_gets_helpful_response():
    out = run(build_graph(OfflineLLM()), "t6", "   ")

    assert out["messages"][-1].content == (
        "Please enter a message so I can help you."
    )


def test_separate_threads_have_independent_state():
    graph = build_graph(OfflineLLM())

    out1 = run(graph, "thread_a", "hello")
    out2 = run(graph, "thread_b", "send Ravi: order ready")

    assert not out1.get("pending_action")
    assert out2["pending_action"]["name"] == "send_message"


def test_lookup_empty_result_is_handled():
    out = run(build_graph(OfflineLLM()), "t7", "find nonexistentcustomer12345")

    assert out["messages"][-1].content


# Day 13: Model retry tests

class FlakyLLM:
    """A test model that fails a specified number of times."""

    def __init__(self, failures):
        self.failures = failures
        self.attempts = 0

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.attempts += 1

        if self.attempts <= self.failures:
            raise RuntimeError("Temporary model failure")

        return AIMessage(content="Model recovered successfully.")


def test_model_retries_after_temporary_failure():
    fake_model = FlakyLLM(failures=1)
    graph = build_graph(fake_model)

    out = run(graph, "retry_success", "hello")

    assert fake_model.attempts == 2
    assert out["messages"][-1].content == "Model recovered successfully."


def test_model_stops_after_three_failed_attempts():
    fake_model = FlakyLLM(failures=3)
    graph = build_graph(fake_model)

    with pytest.raises(RuntimeError, match="Temporary model failure"):
        run(graph, "retry_failure", "hello")

    assert fake_model.attempts == 3
