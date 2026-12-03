"""
agents/service.py — Service Agent.

Handles service enquiries, prices, durations, and preliminary quotations.
Never invents prices — every price comes from tools.get_service_*().
"""
from __future__ import annotations

import json
import logging

from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage, HumanMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

from config import settings
import tools

log = logging.getLogger(__name__)


# ─── LangChain tools (thin wrappers around tools.py) ────

@tool
def list_all_services() -> str:
    """List every service offered by the garage with price and duration."""
    rows = [
        {"name": s.name, "price_inr": s.price_inr,
         "duration_minutes": s.duration_minutes,
         "description": s.description}
        for s in tools.get_services()
    ]
    return json.dumps(rows, ensure_ascii=False)


@tool
def lookup_service_price(name: str) -> str:
    """Look up the exact price and duration for a service by name.
    Use this instead of guessing. `name` is a partial or full service name."""
    try:
        return json.dumps(tools.get_service_price(name), ensure_ascii=False)
    except ValueError as e:
        # give the agent a list of valid services so it can recover
        names = [s.name for s in tools.get_services()]
        return json.dumps({"error": str(e), "available_services": names})


@tool
def preliminary_quote(service_names: list[str]) -> str:
    """Build a preliminary quotation from one or more service names.
    Returns line items and total in INR."""
    ids = []
    for n in service_names:
        svc = tools.find_service_by_name(n)
        if svc is None:
            return json.dumps({"error": f"service not found: {n}"})
        ids.append(svc.id)
    return json.dumps(tools.create_preliminary_quotation(ids), ensure_ascii=False)


_TOOLS = [list_all_services, lookup_service_price, preliminary_quote]


_SYSTEM = """You are the Service Agent at an independent automobile garage in India.

Rules:
- Every price you state MUST come from calling a tool. Never invent prices.
- Always quote prices in Indian Rupees with the ₹ symbol (e.g. ₹1,499).
- If the customer asks about a service you can't find, list what IS available.
- Be concise and friendly. One or two sentences unless the customer asks for detail.
"""


def _llm():
    if not settings.llm_configured():
        raise RuntimeError("GROQ_API_KEY not set")
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0,
    ).bind_tools(_TOOLS)


def service_node(state: dict) -> dict:
    """LangGraph node: run the tool-calling loop until the LLM answers."""
    llm = _llm()
    messages: list[BaseMessage] = [SystemMessage(content=_SYSTEM)] + state["messages"]

    # bounded tool-calling loop (max 4 hops to avoid runaway)
    for _ in range(4):
        resp = llm.invoke(messages)
        messages.append(resp)
        tool_calls = getattr(resp, "tool_calls", None) or []
        if not tool_calls:
            return {"reply": (resp.content or "").strip(), "messages": [resp]}

        for call in tool_calls:
            name = call["name"]
            args = call.get("args", {}) or {}
            fn = {t.name: t for t in _TOOLS}.get(name)
            if fn is None:
                result = json.dumps({"error": f"unknown tool {name}"})
            else:
                try:
                    result = fn.invoke(args)
                except Exception as e:  # noqa: BLE001
                    result = json.dumps({"error": str(e)})
            messages.append(
                ToolMessage(content=result, tool_call_id=call["id"])
            )

    return {"reply": "Sorry, I couldn't finish that lookup. Please try again.",
            "messages": messages[-1:]}