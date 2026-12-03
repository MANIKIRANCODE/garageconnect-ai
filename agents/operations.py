"""
agents/operations.py — Operations Agent.

Handles repair-progress enquiries. When a customer asks about their
appointment status, this agent looks up their appointments by telegram_id.
Owner-only workflows (create WO, assign mechanic) are exposed as tools
used by the owner_approval / API layer, not through the customer chat.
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
def my_appointments(telegram_id: int) -> str:
    """Return this customer's appointments with status and date."""
    cust = tools.get_customer_by_telegram(telegram_id)
    if cust is None:
        return json.dumps({"found": False, "reason": "customer not registered"})
    appts = tools.get_customer_appointments(cust.id)
    rows = [{"appointment_id": a.id, "status": a.status,
             "date": a.preferred_date.isoformat(),
             "time": a.preferred_time.strftime("%H:%M")}
            for a in appts]
    return json.dumps({"found": True, "appointments": rows}, ensure_ascii=False)


@tool
def work_order_for(appointment_id: str) -> str:
    """Get the work-order progress notes for a given appointment."""
    from db import get_records
    wos = [w for w in get_records("work_orders") if w.appointment_id == appointment_id]
    if not wos:
        return json.dumps({"found": False})
    wo = wos[0]
    return json.dumps({"found": True, "status": wo.status,
                       "notes": wo.progress_notes}, ensure_ascii=False)


_TOOLS = [my_appointments, work_order_for]


_SYSTEM = """You are the Operations Agent. You help a customer check the
status of their own appointments and repairs.

Rules:
- Only look up appointments for the caller's telegram_id — never for anyone
  else, and never look up appointments by ID that the customer guessed.
- If the customer has no appointments, say so.
- Report status plainly: pending (awaiting owner approval), approved, in progress,
  completed, or rejected.
- Do not reveal other customers' data.
"""


def _llm():
    if not settings.llm_configured():
        raise RuntimeError("GROQ_API_KEY not set")
    return ChatGroq(api_key=settings.groq_api_key,
                    model=settings.groq_model,
                    temperature=0).bind_tools(_TOOLS)


def operations_node(state: dict) -> dict:
    llm = _llm()
    tg = state.get("telegram_id", 0)
    sys_msg = SystemMessage(
        content=_SYSTEM + f"\n\nCaller telegram_id = {tg}. "
                          f"Use this value when calling my_appointments."
    )
    messages: list[BaseMessage] = [sys_msg] + state["messages"]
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
    return {"reply": "I couldn't fetch your appointment status right now.",
            "messages": messages[-1:]}
