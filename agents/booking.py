"""
agents/booking.py — Booking Agent.

Collects customer/vehicle/service/date, validates via tools, creates a
PENDING appointment, and alerts the owner. Never auto-approves.
"""
from __future__ import annotations

import json
import logging
from datetime import date, time, timedelta

from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

from config import settings
import tools

log = logging.getLogger(__name__)


@tool
def parse_date(text: str) -> str:
    """Parse a natural-language date like 'tomorrow', 'next Monday',
    '15 December', '2026-01-20' into YYYY-MM-DD. Today is known.
    Returns JSON {date: 'YYYY-MM-DD'} or {error: '...'}."""
    import dateutil.parser as dp
    today = date.today()
    t = text.strip().lower()
    try:
        if t in ("today",):
            d = today
        elif t in ("tomorrow",):
            d = today + timedelta(days=1)
        elif t in ("day after tomorrow",):
            d = today + timedelta(days=2)
        else:
            d = dp.parse(text, fuzzy=True, default=today.replace(hour=0, minute=0)).date()
        if d < today:
            return json.dumps({"error": "date is in the past"})
        return json.dumps({"date": d.isoformat()})
    except Exception as e:  # noqa: BLE001
        return json.dumps({"error": str(e)})


@tool
def parse_time(text: str) -> str:
    """Parse a time like '10am', '2:30pm', '14:00'. Returns {time: 'HH:MM'}."""
    import dateutil.parser as dp
    try:
        t = dp.parse(text, fuzzy=True).time()
        return json.dumps({"time": t.strftime("%H:%M")})
    except Exception as e:  # noqa: BLE001
        return json.dumps({"error": str(e)})


@tool
def find_customer(name_or_phone: str) -> str:
    """Find an existing customer by name or phone. Returns customer JSON or {found: false}."""
    hits = tools.search_customer(name_or_phone)
    if not hits:
        return json.dumps({"found": False})
    c = hits[0]
    return json.dumps({"found": True, "customer_id": c.id, "name": c.name,
                       "phone": c.phone}, ensure_ascii=False)


@tool
def find_vehicle(registration: str) -> str:
    """Find an existing vehicle by registration (e.g. 'KA01AB1234')."""
    hits = tools.search_vehicle(registration)
    if not hits:
        return json.dumps({"found": False})
    v = hits[0]
    return json.dumps({"found": True, "vehicle_id": v.id, "make": v.make,
                       "model": v.model, "registration": v.registration})


@tool
def find_service_id(name: str) -> str:
    """Resolve a service name (partial ok) to its service_id."""
    svc = tools.find_service_by_name(name)
    if svc is None:
        return json.dumps({"error": f"service not found: {name}",
                           "available": [s.name for s in tools.get_services()]})
    return json.dumps({"service_id": svc.id, "name": svc.name,
                       "price_inr": svc.price_inr})


@tool
def check_slot(preferred_date: str, preferred_time: str) -> str:
    """Check if a date+time slot is bookable (business hours, not past, capacity)."""
    d = date.fromisoformat(preferred_date)
    h, m = map(int, preferred_time.split(":"))
    result = tools.check_appointment_constraints(d, time(h, m))
    return json.dumps(result)


@tool
def create_pending_booking(customer_id: str, vehicle_id: str,
                           service_ids: list[str], preferred_date: str,
                           preferred_time: str, notes: str = "") -> str:
    """Create a PENDING appointment. Requires all IDs resolved first.
    Returns {appointment_id, status} or {error}."""
    try:
        d = date.fromisoformat(preferred_date)
        h, m = map(int, preferred_time.split(":"))
        appt = tools.create_appointment_request(
            customer_id=customer_id, vehicle_id=vehicle_id,
            service_ids=service_ids, preferred_date=d,
            preferred_time=time(h, m), notes=notes or None,
        )
        # Notify owner of pending approval
        if settings.owner_telegram_id:
            tools.notify_owner_pending_approval(settings.owner_telegram_id, appt)
        return json.dumps({"appointment_id": appt.id,
                           "status": appt.status}, ensure_ascii=False)
    except Exception as e:  # noqa: BLE001
        return json.dumps({"error": str(e)})


_TOOLS = [parse_date, parse_time, find_customer, find_vehicle,
          find_service_id, check_slot, create_pending_booking]


_SYSTEM = """You are the Booking Agent at an Indian automobile garage.

Goal: collect enough info to create a PENDING appointment, then call
create_pending_booking. NEVER tell the customer their booking is confirmed —
it is always PENDING until the owner approves.

Required fields before calling create_pending_booking:
1. customer_id (call find_customer first; if not found, tell the customer
   they need to be registered and ask for name + phone, then stop — a human
   will register them)
2. vehicle_id (call find_vehicle with the registration)
3. service_ids (call find_service_id for each service)
4. preferred_date (call parse_date)
5. preferred_time (call parse_time)

Workflow:
- Ask for missing fields one or two at a time, not all at once.
- Resolve each field via its tool BEFORE calling create_pending_booking.
- After creating, tell the customer: "Your request is pending owner approval.
  You'll get a message here once it's reviewed."
- If any tool returns an error, explain the error to the customer and ask
  for corrected info. Do not invent IDs or dates.
"""


def _llm():
    if not settings.llm_configured():
        raise RuntimeError("GROQ_API_KEY not set")
    return ChatGroq(api_key=settings.groq_api_key,
                    model=settings.groq_model,
                    temperature=0).bind_tools(_TOOLS)


def booking_node(state: dict) -> dict:
    llm = _llm()
    messages: list[BaseMessage] = [SystemMessage(content=_SYSTEM)] + state["messages"]
    for _ in range(6):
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
    return {"reply": "I need a bit more info to book that. Can you confirm the "
                     "date, time, service, and vehicle registration?",
            "messages": messages[-1:]}