"""
agents/retention.py — Retention & Business Intelligence Agent.

Owner-only. Answers revenue, popularity, conversion, returning-customer
questions using tools analytics helpers.
"""
from __future__ import annotations

import json
import logging

from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

from config import settings
import tools

log = logging.getLogger(__name__)


@tool
def revenue() -> str:
    """Total invoiced, collected, outstanding amounts."""
    return json.dumps(tools.revenue_summary())


@tool
def popular() -> str:
    """Most-booked services."""
    return json.dumps(tools.popular_services(), ensure_ascii=False)


@tool
def conversion() -> str:
    """Booking conversion (pending → approved)."""
    return json.dumps(tools.booking_conversion())


@tool
def returning() -> str:
    """Customers with 2+ appointments."""
    return json.dumps(tools.returning_customers(), ensure_ascii=False)


_TOOLS = [revenue, popular, conversion, returning]


_SYSTEM = """You are the Business Intelligence Agent. You answer the OWNER's
questions about the garage business.

Rules:
- Numbers must come from tools. Never invent metrics.
- Quote money in ₹.
- Keep answers short unless the owner asks for detail.
"""


def _llm():
    if not settings.llm_configured():
        raise RuntimeError("GROQ_API_KEY not set")
    return ChatGroq(api_key=settings.groq_api_key,
                    model=settings.groq_model,
                    temperature=0).bind_tools(_TOOLS)


def retention_node(state: dict) -> dict:
    llm = _llm()
    messages: list[BaseMessage] = [SystemMessage(content=_SYSTEM)] + state["messages"]
    for _ in range(4):
        resp = llm.invoke(messages)
        messages.append(resp)
        calls = getattr(resp, "tool_calls", None) or []
        if not calls:
            return {"reply": (resp.content or "").strip(), "messages": [resp]}
        for call in calls:
            fn = {t.name: t for t in _TOOLS}.get(call["name"])
            try:
                result = fn.invoke(call.get("args", {})) if fn else json.dumps(
                    {"error": f"unknown tool {call['name']}"})
            except Exception as e:  # noqa: BLE001
                result = json.dumps({"error": str(e)})
            messages.append(ToolMessage(content=result, tool_call_id=call["id"]))
    return {"reply": "I couldn't fetch the metrics right now.",
            "messages": messages[-1:]}