"""
agents/inventory.py — Inventory Agent.

Answers spare-part questions from real inventory records.
Never invents stock quantities.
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
def search_part(query: str) -> str:
    """Search inventory for a part by name or part number."""
    rows = [
        {"part_name": i.part_name, "part_number": i.part_number,
         "quantity": i.quantity, "unit_price_inr": i.unit_price_inr,
         "low_stock": i.is_low_stock}
        for i in tools.search_parts(query)
    ]
    return json.dumps(rows, ensure_ascii=False)


@tool
def stock_status(part_name: str) -> str:
    """Get exact stock quantity for one part."""
    return json.dumps(tools.check_stock(part_name), ensure_ascii=False)


@tool
def low_stock() -> str:
    """List all parts at or below reorder level."""
    rows = [
        {"part_name": i.part_name, "quantity": i.quantity,
         "reorder_level": i.reorder_level}
        for i in tools.low_stock_items()
    ]
    return json.dumps(rows, ensure_ascii=False)


_TOOLS = [search_part, stock_status, low_stock]


_SYSTEM = """You are the Inventory Agent at an Indian automobile garage.

Rules:
- Every stock number MUST come from a tool call. Never guess quantities.
- Always quote prices in ₹ (e.g. ₹1,800).
- If a part is not found, say so plainly and suggest a similar part if one exists.
- If a part is low_stock, mention that it may need to be ordered.
- Be concise.
"""


def _llm():
    if not settings.llm_configured():
        raise RuntimeError("GROQ_API_KEY not set")
    return ChatGroq(api_key=settings.groq_api_key,
                    model=settings.groq_model,
                    temperature=0).bind_tools(_TOOLS)


def inventory_node(state: dict) -> dict:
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
    return {"reply": "I couldn't fetch stock right now. Please try again.",
            "messages": messages[-1:]}