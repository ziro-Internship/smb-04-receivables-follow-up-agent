"""Helpers for structured agent responses."""

import os

from app.schemas import AgentResponse


def validate_agent_response(
    response: str,
    action: str = "none",
    requires_approval: bool = False,
) -> AgentResponse:
    """Validate and return a structured agent response."""

    return AgentResponse(
        response=response,
        action=action,
        requires_approval=requires_approval,
    )


def get_structured_llm():
    """Create a LangChain model that returns structured AgentResponse data."""

    model = os.getenv("LLM_MODEL", "").strip()

    if not model:
        return None

    from langchain.chat_models import init_chat_model

    return init_chat_model(model, temperature=0).with_structured_output(
        AgentResponse
    )