"""Optional Langfuse tracing and local span collection (Day 15).

Tracing is completely opt-in:
- When LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY are set in the environment
  (and `langfuse` is installed), callbacks stream traces to Langfuse.
- When keys are missing, the agent still runs with zero errors.
- LocalTraceCollector captures lightweight per-run span metrics in memory for
  evals/run_evals.py and tests even without network credentials.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler

logger = logging.getLogger(__name__)

_PLACEHOLDER_PREFIXES = ("your_", "pk-lf-...", "sk-lf-...")


def _is_real_value(value: str | None) -> bool:
    """Return True if an env value is non-empty and not a placeholder."""
    if not value:
        return False
    stripped = value.strip()
    if not stripped:
        return False
    lower = stripped.lower()
    return not any(lower.startswith(prefix) for prefix in _PLACEHOLDER_PREFIXES)


def get_langfuse_host() -> str:
    """Read Langfuse host URL from LANGFUSE_HOST or LANGFUSE_BASE_URL."""
    host = (
        os.getenv("LANGFUSE_HOST")
        or os.getenv("LANGFUSE_BASE_URL")
        or "https://cloud.langfuse.com"
    )
    return host.strip()


def is_langfuse_enabled() -> bool:
    """Return True when both Langfuse keys are configured."""
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")
    return _is_real_value(public_key) and _is_real_value(secret_key)


def get_langfuse_callbacks(
    *,
    session_id: str | None = None,
    user_id: str | None = None,
    trace_name: str | None = None,
    tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> list[Any]:
    """Return a Langfuse LangChain CallbackHandler list when configured.

    Compatible with Langfuse SDK v3-v5 (`langfuse.langchain.CallbackHandler`)
    and v2 (`langfuse.callback.CallbackHandler`). Returns [] if disabled or
    unavailable.
    """
    if not is_langfuse_enabled():
        return []

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
    secret_key = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
    host = get_langfuse_host()

    # Langfuse v3-v5 reads LANGFUSE_BASE_URL; mirror LANGFUSE_HOST if unset.
    if not os.getenv("LANGFUSE_BASE_URL"):
        os.environ["LANGFUSE_BASE_URL"] = host

    # Try modern Langfuse SDK (v3-v5).
    try:
        from langfuse import Langfuse
        from langfuse.langchain import CallbackHandler

        Langfuse(public_key=public_key, secret_key=secret_key, host=host)
        handler = CallbackHandler(public_key=public_key)
        return [handler]
    except ImportError:
        pass
    except Exception:
        logger.warning(
            "Failed to initialize Langfuse v3+ CallbackHandler",
            exc_info=True,
        )
        return []

    # Fallback for Langfuse SDK v2.
    try:
        from langfuse.callback import CallbackHandler as LegacyCallbackHandler

        handler = LegacyCallbackHandler(
            public_key=public_key,
            secret_key=secret_key,
            host=host,
            session_id=session_id,
            user_id=user_id,
            trace_name=trace_name,
            tags=tags,
            metadata=metadata,
        )
        return [handler]
    except Exception:
        logger.warning(
            "Failed to initialize Langfuse v2 CallbackHandler",
            exc_info=True,
        )
        return []


def flush_langfuse() -> None:
    """Flush buffered Langfuse events without failing the caller."""
    if not is_langfuse_enabled():
        return

    try:
        from langfuse import get_client

        client = get_client()
        if client is not None and hasattr(client, "flush"):
            client.flush()
    except Exception:
        logger.warning("Failed to flush Langfuse client", exc_info=True)


class LocalTraceCollector(BaseCallbackHandler):
    """In-memory LangChain callback handler for local trace inspection."""

    def __init__(self, trace_name: str = "receivables-agent") -> None:
        self.trace_name = trace_name
        self._start_times: dict[str, float] = {}
        self.spans: list[dict[str, Any]] = []

    def _begin(
        self,
        run_id: UUID,
        event_type: str,
        name: str,
        extra: dict[str, Any] | None = None,
    ) -> None:
        key = str(run_id)
        self._start_times[key] = time.perf_counter()
        self.spans.append(
            {
                "run_id": key,
                "event_type": event_type,
                "name": name,
                "status": "running",
                "latency_ms": 0.0,
                "error": None,
                **(extra or {}),
            }
        )

    def _finish(
        self,
        run_id: UUID,
        status: str = "ok",
        error: BaseException | None = None,
    ) -> None:
        key = str(run_id)
        start = self._start_times.pop(key, None)
        latency_ms = (
            round((time.perf_counter() - start) * 1000, 2)
            if start is not None
            else 0.0
        )
        for span in reversed(self.spans):
            if span["run_id"] == key:
                span["status"] = status
                span["latency_ms"] = latency_ms
                if error is not None:
                    span["error"] = f"{type(error).__name__}: {error}"
                break

    def on_chain_start(
        self,
        serialized: dict[str, Any] | None,
        inputs: dict[str, Any],
        *,
        run_id: UUID,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        span_name = name or (serialized or {}).get("name") or "chain"
        self._begin(run_id, "chain", span_name)

    def on_chain_end(
        self,
        outputs: Any,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        self._finish(run_id, status="ok")

    def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        self._finish(run_id, status="error", error=error)

    def on_tool_start(
        self,
        serialized: dict[str, Any] | None,
        input_str: str,
        *,
        run_id: UUID,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        tool_name = name or (serialized or {}).get("name") or "tool"
        self._begin(run_id, "tool", tool_name, {"tool_name": tool_name})

    def on_tool_end(
        self,
        output: Any,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        self._finish(run_id, status="ok")

    def on_tool_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        self._finish(run_id, status="error", error=error)

    def on_chat_model_start(
        self,
        serialized: dict[str, Any] | None,
        messages: Any,
        *,
        run_id: UUID,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        model_name = name or (serialized or {}).get("name") or "llm"
        self._begin(run_id, "llm", model_name)

    def on_llm_end(
        self,
        response: Any,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        self._finish(run_id, status="ok")

    def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        self._finish(run_id, status="error", error=error)

    def summary(self) -> dict[str, Any]:
        """Return compact metrics suitable for eval reports."""
        tool_spans = [s for s in self.spans if s["event_type"] == "tool"]
        chain_spans = [s for s in self.spans if s["event_type"] == "chain"]
        llm_spans = [s for s in self.spans if s["event_type"] == "llm"]
        errors = [s for s in self.spans if s["status"] == "error"]
        return {
            "trace_name": self.trace_name,
            "span_count": len(self.spans),
            "chain_spans": len(chain_spans),
            "llm_spans": len(llm_spans),
            "tool_spans": [s["name"] for s in tool_spans],
            "error_count": len(errors),
            "errors": [s["error"] for s in errors if s["error"]],
        }


def build_run_config(
    thread_id: str,
    *,
    trace_name: str = "receivables-agent",
    user_id: str | None = None,
    tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
    extra_callbacks: list[Any] | None = None,
) -> dict[str, Any]:
    """Build a LangGraph invoke config wired with optional Langfuse tracing."""
    run_tags = list(tags or [])
    run_metadata: dict[str, Any] = dict(metadata or {})
    run_metadata.setdefault("langfuse_session_id", thread_id)
    if user_id:
        run_metadata.setdefault("langfuse_user_id", user_id)
    if run_tags:
        run_metadata.setdefault("langfuse_tags", run_tags)

    callbacks: list[Any] = list(
        get_langfuse_callbacks(
            session_id=thread_id,
            user_id=user_id,
            trace_name=trace_name,
            tags=run_tags or None,
            metadata=run_metadata,
        )
    )
    if extra_callbacks:
        callbacks.extend(extra_callbacks)

    config: dict[str, Any] = {
        "configurable": {"thread_id": thread_id},
        "run_name": trace_name,
        "metadata": run_metadata,
    }
    if run_tags:
        config["tags"] = run_tags
    if callbacks:
        config["callbacks"] = callbacks
    return config
