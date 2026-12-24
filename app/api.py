
"""HTTP API for your agent (Day 12). Run: uvicorn app.api:app --reload"""

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from langchain_core.messages import HumanMessage, ToolMessage
from pydantic import BaseModel, Field

from app.graph import build_graph

load_dotenv()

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


@app.post("/chat")
def chat(body: ChatIn):
    config = {
        "configurable": {
            "thread_id": body.thread_id
        }
    }

    out = graph.invoke(
        {"messages": [HumanMessage(content=body.message)]},
        config,
    )

    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
    }


@app.post("/approve")
def approve(body: ApproveIn):
    config = {
        "configurable": {
            "thread_id": body.thread_id
        }
    }

    current_state = graph.get_state(config)
    values = current_state.values

    pending_action = values.get("pending_action")

    if not pending_action:
        raise HTTPException(
            status_code=400,
            detail="No action is waiting for approval.",
        )

    if not body.approve:
        graph.update_state(
            config,
            {
                "pending_action": None,
                "approved": False,
            },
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

    if tool_messages:
        reply = tool_messages[-1].content
    else:
        reply = out["messages"][-1].content

    return {
        "reply": reply,
        "pending_action": out.get("pending_action"),
    }
