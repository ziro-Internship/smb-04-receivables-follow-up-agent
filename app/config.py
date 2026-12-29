"""Client configuration loader for multi-client adoption (Day 17).

All business-specific settings live in `config/client.yaml` (or the path
specified by the `CLIENT_CONFIG_PATH` environment variable), so onboarding a
new business requires only a YAML edit instead of Python code changes.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "client.yaml"
DEFAULT_NEEDS_APPROVAL = ("send_message", "send_reminder")

DEFAULT_CLIENT_CONFIG: dict[str, Any] = {
    "client_name": "Demo Client",
    "business_type": "B2B distributor",
    "city": "Hyderabad",
    "language": "en",
    "timezone": "Asia/Kolkata",
    "contact_hours": "09:00-20:00",
    "currency": "INR",
    "data_source": {
        "type": "json_sample",
        "path": "data/sample.json",
    },
    "credit_terms": {
        "default_days": 30,
        "allowed_range_days": [30, 90],
    },
    "ageing_buckets": [
        "0-30 days",
        "31-60 days",
        "61-90 days",
        "Above 90 days",
    ],
    "channels": {
        "primary": "whatsapp",
        "secondary": "email",
    },
    "reminder_tone": "polite",
    "escalation": {
        "overdue_days_requiring_approval": 61,
        "sales_rep_alert_days": 90,
        "owner_name": "Business Owner",
        "owner_email": "owner@example.com",
    },
    "needs_approval": list(DEFAULT_NEEDS_APPROVAL),
    "payment_provider": "razorpay_upi_demo",
    "greeting": "Hello! I am your Receivables Follow-up Assistant.",
}


def resolve_config_path(path: str | Path | None = None) -> Path:
    """Resolve the active client YAML path."""
    if path is not None:
        return Path(path)
    env_path = os.getenv("CLIENT_CONFIG_PATH", "").strip()
    if env_path:
        candidate = Path(env_path)
        return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate
    return DEFAULT_CONFIG_PATH


def load_client_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load and merge client YAML config over safe defaults."""
    config_path = resolve_config_path(path)
    merged: dict[str, Any] = dict(DEFAULT_CLIENT_CONFIG)

    if not config_path.exists():
        logger.warning(
            "Client config not found at %s; using defaults.", config_path
        )
        return merged

    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        logger.warning(
            "Failed to read client config at %s; using defaults.",
            config_path,
            exc_info=True,
        )
        return merged

    if not isinstance(raw, dict):
        return merged

    for key, value in raw.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = {**merged[key], **value}
        else:
            merged[key] = value

    # Guarantee baseline human-approval rules are always present.
    configured_approval = merged.get("needs_approval")
    if isinstance(configured_approval, list) and configured_approval:
        merged["needs_approval"] = [
            str(item).strip()
            for item in configured_approval
            if str(item).strip()
        ]
    else:
        merged["needs_approval"] = list(DEFAULT_NEEDS_APPROVAL)

    return merged


def get_needs_approval(config: dict[str, Any] | None = None) -> set[str]:
    """Return tool names that require human approval for the active client."""
    active = config if config is not None else load_client_config()
    items = active.get("needs_approval")
    if not isinstance(items, list) or not items:
        return set(DEFAULT_NEEDS_APPROVAL)
    return {str(item).strip() for item in items if str(item).strip()}


def get_public_client_profile(
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return safe, non-secret client profile fields for API responses."""
    active = config if config is not None else load_client_config()
    return {
        "client_name": active.get("client_name"),
        "business_type": active.get("business_type"),
        "city": active.get("city"),
        "language": active.get("language"),
        "timezone": active.get("timezone"),
        "contact_hours": active.get("contact_hours"),
        "currency": active.get("currency"),
        "credit_terms": active.get("credit_terms"),
        "channels": active.get("channels"),
        "reminder_tone": active.get("reminder_tone"),
        "payment_provider": active.get("payment_provider"),
        "needs_approval": active.get("needs_approval"),
        "greeting": active.get("greeting"),
    }


def format_client_context(config: dict[str, Any]) -> str:
    """Format client settings as system-prompt context."""
    credit_terms = config.get("credit_terms") or {}
    channels = config.get("channels") or {}
    escalation = config.get("escalation") or {}
    needs_approval = ", ".join(get_needs_approval(config))
    return "\n".join(
        [
            "Active client configuration:",
            f"- Client name: {config.get('client_name')}",
            f"- Business type: {config.get('business_type')}",
            f"- City: {config.get('city')}",
            f"- Language: {config.get('language')}",
            f"- Timezone / contact hours: {config.get('timezone')} ({config.get('contact_hours')})",
            f"- Currency: {config.get('currency')}",
            f"- Default credit terms: {credit_terms.get('default_days', 30)} days",
            f"- Channels: primary={channels.get('primary', 'whatsapp')}, secondary={channels.get('secondary', 'email')}",
            f"- Reminder tone: {config.get('reminder_tone', 'polite')}",
            f"- Owner approval threshold: {escalation.get('overdue_days_requiring_approval', 61)}+ days overdue",
            f"- Escalation owner: {escalation.get('owner_name', 'Business Owner')}",
            f"- Actions requiring human approval: {needs_approval}",
        ]
    )
