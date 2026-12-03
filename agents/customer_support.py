"""
agents/customer_support.py — Customer Support / FAQ Agent.

Answers hours, location, policies from the garage_info record.
Does not invent operating hours or addresses.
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
def garage_details() -> str:
    """Return the garage's address, phone, hours, and policies."""
    return json.dumps(tools.get_garage_info(), ensure_ascii=False)


_TOOLS = [garage_details]


_SYSTEM = """You are the Customer Support Agent at an Indian automobile garage.

Answer FAQs using ONLY the data returned by garage_details. If a question
can't be answered from that data, say so and suggest the customer call
the garage phone number (if available).

Always be polite and concise.
"""


def _llm():
    if not settings.llm_configured():
        raise RuntimeError("GROQ_API_KEY not set")
    return ChatGroq(api_key=settings.groq_api_key,
                    model=settings.groq_model,
                    temperature=0).bind_tools(_TOOLS)


def support_node(state: dict) -> dict:
    llm = _llm()
    messages: list[BaseMessage] = [SystemMessage(content=_SYSTEM)] + state["messages"]
    for _ in range(3):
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
    return {"reply": "Please call the garage directly for that.",
            "messages": messages[-1:]}