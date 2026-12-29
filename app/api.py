
"""HTTP API for the receivables agent (Days 12-13)."""

import logging

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import HumanMessage, ToolMessage
from pydantic import BaseModel, Field

from app.config import get_public_client_profile
from app.graph import build_graph
from app.tracing import build_run_config

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Agent API")
graph = build_graph()


class ChatIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class ApproveIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    approve: bool


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/client")
def client_profile():
    return get_public_client_profile()


@app.post("/chat")
def chat(body: ChatIn):
    config = build_run_config(
        thread_id=body.thread_id,
        trace_name="api:chat",
        tags=["api", "chat"],
    )

    try:
        out = graph.invoke(
            {"messages": [HumanMessage(content=body.message)]},
            config,
        )

        return {
            "reply": out["messages"][-1].content,
            "pending_action": out.get("pending_action"),
        }

    except Exception as exc:
        logger.exception("Chat request failed")

        raise HTTPException(
            status_code=503,
            detail="The assistant is temporarily unavailable. Please try again.",
        ) from exc


@app.post("/approve")
def approve(body: ApproveIn):
    config = build_run_config(
        thread_id=body.thread_id,
        trace_name="api:approve",
        tags=["api", "approve"],
        metadata={"approved": body.approve},
    )

    try:
        current_state = graph.get_state(config)
        pending_action = current_state.values.get("pending_action")

        if not pending_action:
            raise HTTPException(
                status_code=400,
                detail="No action is waiting for approval.",
            )

        if not body.approve:
            graph.update_state(
                config,
                {"pending_action": None, "approved": False},
            )

            return {
                "reply": "Okay, I won't do that.",
                "pending_action": None,
            }

        graph.update_state(
            config,
            {"approved": True},
            as_node="agent",
        )

        out = graph.invoke(None, config)

        tool_messages = [
            message
            for message in out["messages"]
            if isinstance(message, ToolMessage)
        ]

        reply = (
            tool_messages[-1].content
            if tool_messages
            else out["messages"][-1].content
        )

        return {
            "reply": reply,
            "pending_action": out.get("pending_action"),
        }

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception("Approval request failed")

        raise HTTPException(
            status_code=503,
            detail="The approval request could not be completed. Please try again.",
        ) from exc


app.mount(
    "/",
    StaticFiles(directory="app/static", html=True),
    name="static",
)
