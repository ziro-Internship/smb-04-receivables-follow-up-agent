
"""Picks the language model (Day 8).

Without LLM_MODEL, OfflineLLM provides rule-based tool calling
for local development and testing.
"""

import os
import re
import uuid

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)


class OfflineLLM:
    """Rule-based stand-in for an LLM."""

    def __init__(self):
        self.tool_names = set()

    def bind_tools(self, tools):
        self.tool_names = {tool.name for tool in tools}
        return self

    def invoke(self, messages: list[BaseMessage]) -> AIMessage:
        last = messages[-1]

        if isinstance(last, ToolMessage):
            return AIMessage(
                content=f"Here is what I found: {last.content}"
            )

        text = last.content if isinstance(last, HumanMessage) else ""
        text = text if isinstance(text, str) else str(text)
        text = text.strip()

        # Send a payment reminder (human approval is handled by the graph).
        match = re.search(
            r"\bsend\s+(?:a\s+)?(?:payment\s+)?reminder\b.*?\b(INV\d+)\b",
            text,
            re.IGNORECASE,
        )
        if match:
            return _call(
                "send_reminder",
                {"invoice_id": match.group(1)},
                self.tool_names,
            )

        # Draft a reminder without sending it.
        match = re.search(
            r"\b(?:draft|prepare)\s+(?:a\s+)?(?:payment\s+)?reminder\b.*?\b(INV\d+)\b",
            text,
            re.IGNORECASE,
        )
        if match:
            return _call(
                "draft_reminder",
                {"invoice_id": match.group(1)},
                self.tool_names,
            )

        # Retrieve invoice document/details.
        match = re.search(
            r"\b(?:invoice\s+document|invoice\s+details|details\s+of\s+invoice)\b.*?\b(INV\d+)\b",
            text,
            re.IGNORECASE,
        )
        if match:
            return _call(
                "get_invoice_document",
                {"invoice_id": match.group(1)},
                self.tool_names,
            )

        # Search payment promises.
        if re.search(
            r"\bpayment promises?\b|\bpromises?\b",
            text,
            re.IGNORECASE,
        ):
            match = re.search(r"\b(?:INV\d+|P\d+)\b", text, re.IGNORECASE)
            query = match.group(0) if match else text.split()[-1]
            return _call(
                "search_payment_promises",
                {"query": query},
                self.tool_names,
            )

        # Check invoice status and outstanding balance first.
        if re.search(
            r"\b(invoice|status|outstanding|balance|unpaid|paid)\b",
            text,
            re.IGNORECASE,
        ):
            match = re.search(r"\bINV\d+\b", text, re.IGNORECASE)
            if match:
                return _call(
                    "lookup_invoice",
                    {"query": match.group(0)},
                    self.tool_names,
                )

        # Look up actual payment transactions.
        if re.search(r"\bpayment\b", text, re.IGNORECASE):
            match = re.search(
                r"\b(?:INV\d+|PAY\d+)\b",
                text,
                re.IGNORECASE,
            )
            if match:
                return _call(
                    "lookup_payment",
                    {"query": match.group(0)},
                    self.tool_names,
                )

        # Search invoices by payment status.
        match = re.search(
            r"\b(overdue|unpaid|paid)\b",
            text,
            re.IGNORECASE,
        )
        if match and re.search(r"\binvoices?\b", text, re.IGNORECASE):
            return _call(
                "search_invoices",
                {"status": match.group(1).lower()},
                self.tool_names,
            )

        # Look up a specific invoice or customer ID.
        match = re.search(
            r"\b(?:find|look\s*up|search)\s+(?:the\s+)?(?:invoice\s+)?((?:INV|C)\d+)\b",
            text,
            re.IGNORECASE,
        )
        if not match:
            match = re.search(r"\b(INV\d+)\b", text, re.IGNORECASE)

        if match:
            return _call(
                "lookup_invoice",
                {"query": match.group(1)},
                self.tool_names,
            )

        # Existing customer lookup.
        found = re.search(
            r"(?:find|look ?up|search)\s+(.+)",
            text,
            re.IGNORECASE,
        )
        if found:
            return _call(
                "lookup_record",
                {"query": found.group(1).strip(" .?!")},
                self.tool_names,
            )

        # Existing message tool (approval is handled by the graph).
        sent = re.search(
            r"(?:send|message)\s+(\w+)\s*[:,-]\s*(.+)",
            text,
            re.IGNORECASE,
        )
        if sent:
            return _call(
                "send_message",
                {
                    "to": sent.group(1),
                    "text": sent.group(2).strip(),
                },
                self.tool_names,
            )

        return AIMessage(
            content=(
                "I can look up customers and invoices, check payments, "
                "search payment promises, or draft payment reminders."
            )
        )


def _call(name: str, args: dict, available_tools: set) -> AIMessage:
    if name not in available_tools:
        return AIMessage(
            content=f"The requested tool {name} is not available."
        )

    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": name,
                "args": args,
                "id": f"call_{uuid.uuid4().hex[:8]}",
            }
        ],
    )


def get_llm():
    model = os.getenv("LLM_MODEL", "").strip()

    if not model:
        return OfflineLLM()

    from langchain.chat_models import init_chat_model

    return init_chat_model(model, temperature=0)
