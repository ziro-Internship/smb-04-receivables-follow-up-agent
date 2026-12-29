
"""The agent graph (Days 5, 9-11, 13)."""

import inspect
import re
from pathlib import Path
from uuid import uuid4

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.runnables import RunnableConfig, RunnableLambda
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.config import (
    format_client_context,
    get_needs_approval,
    load_client_config,
)
from app.llm import get_llm
from app.retrieval import retrieve_documents
from app.state import AgentState
from app.tools import TOOLS

SYSTEM_PROMPT = (
    Path(__file__).parent / "prompts" / "system.md"
).read_text(encoding="utf-8")


def build_graph(llm=None, checkpointer=None, client_config=None):
    active_config = (
        client_config if client_config is not None else load_client_config()
    )
    active_needs_approval = get_needs_approval(active_config)
    client_context = format_client_context(active_config)
    model = (llm or get_llm()).bind_tools(TOOLS)

    def _invoke_model(messages, config: RunnableConfig | None = None):
        params = inspect.signature(model.invoke).parameters
        accepts_config = "config" in params or any(
            param.kind is inspect.Parameter.VAR_KEYWORD
            for param in params.values()
        )
        if accepts_config and config is not None:
            return model.invoke(messages, config=config)
        return model.invoke(messages)

    # Retry failed model calls up to 3 times while propagating callbacks.
    model_with_retry = RunnableLambda(_invoke_model).with_retry(
        stop_after_attempt=3,
        wait_exponential_jitter=True,
        retry_if_exception_type=(Exception,),
    )

    def agent(state: AgentState, config: RunnableConfig | None = None):
        messages = state["messages"]

        # Find the latest user message.
        user_index = next(
            (
                index
                for index in range(len(messages) - 1, -1, -1)
                if isinstance(messages[index], HumanMessage)
            ),
            -1,
        )

        user_query = (
            messages[user_index].content
            if user_index >= 0
            and isinstance(messages[user_index].content, str)
            else ""
        )

        # Handle empty or whitespace-only messages.
        if not user_query.strip():

            return {
                "messages": [
                    AIMessage(
                        content="Please enter a message so I can help you."
                    )
                ]
            }

        # Do not repeat a simple message after it was executed.
        if any(
            isinstance(message, ToolMessage)
            and message.name == "send_message"
            for message in messages[user_index + 1:]
        ):
            return {}

        # If an existing tool call has been approved,
        # continue to the approval node.
        if (
            state.get("approved")
            and messages
            and isinstance(messages[-1], AIMessage)
            and messages[-1].tool_calls
        ):
            return {}

        # Route simple messaging requests directly.
        match = re.match(
            r"^\s*send\s+([^:]+):\s*(.+?)\s*$",
            user_query,
            re.IGNORECASE,
        )

        if match:
            recipient = match.group(1).strip()
            message_text = match.group(2).strip()
            is_reminder_prefix = recipient.lower() in {
                "reminder",
                "payment reminder",
                "a reminder",
                "a payment reminder",
            }

            if recipient and message_text and not is_reminder_prefix:
                return {
                    "messages": [
                        AIMessage(
                            content=(
                                f'I want to send "{message_text}" '
                                f"to {recipient}. Please approve "
                                "this action."
                            ),
                            tool_calls=[
                                {
                                    "name": "send_message",
                                    "args": {
                                        "to": recipient,
                                        "text": message_text,
                                    },
                                    "id": uuid4().hex,
                                    "type": "tool_call",
                                }
                            ],
                        )
                    ]
                }

        # Retrieve relevant project documents.
        documents = (
            retrieve_documents(user_query)
            if user_query
            else []
        )

        context = "\n\n".join(
            f"Source: {doc['source']}\n{doc['content']}"
            for doc in documents
        )

        system_message = SYSTEM_PROMPT + "\n\n" + client_context

        if context:
            system_message += (
                "\n\nRelevant project documentation:\n"
                + context
                + "\n\nUse this documentation when relevant. "
                "Do not invent information not supported by "
                "the documents."
            )

        # Invoke the model with retry support and tracing config propagation.
        reply = model_with_retry.invoke(
            [
                SystemMessage(content=system_message),
                *messages,
            ],
            config=config,
        )

        return {"messages": [reply]}

    def after_agent(state: AgentState):
        last = state["messages"][-1]

        return (
            "approval"
            if isinstance(last, AIMessage) and last.tool_calls
            else END
        )

    def approval(state: AgentState):
        calls = state["messages"][-1].tool_calls

        risky = [
            call
            for call in calls
            if call["name"] in active_needs_approval
        ]

        if risky and not state.get("approved"):
            return {"pending_action": risky[0]}

        return {
            "pending_action": None,
            "approved": False,
        }

    def after_approval(state: AgentState):
        return (
            END
            if state.get("pending_action")
            else "tools"
        )

    graph_builder = StateGraph(AgentState)

    graph_builder.add_node("agent", agent)
    graph_builder.add_node("approval", approval)
    graph_builder.add_node("tools", ToolNode(TOOLS))

    graph_builder.add_edge(START, "agent")

    graph_builder.add_conditional_edges(
        "agent",
        after_agent,
        ["approval", END],
    )

    graph_builder.add_conditional_edges(
        "approval",
        after_approval,
        ["tools", END],
    )
    graph_builder.add_edge("tools", "agent")

    return graph_builder.compile(
        checkpointer=checkpointer or MemorySaver()
    )
