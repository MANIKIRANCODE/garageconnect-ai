"""
agents/owner_approval.py — Owner Approval handler.

Deterministic — no LLM. Called by bot.py when the verified owner issues
/approve or /reject. Verifies appointment ID, records the decision,
notifies the customer.
"""
from __future__ import annotations

import logging

import tools

log = logging.getLogger(__name__)


def handle_approve(appointment_id: str, owner_telegram_id: int) -> str:
    try:
        appt = tools.approve_appointment(appointment_id, owner_telegram_id)
        tools.notify_customer_booking_decision(appt)
        return f"✅ Approved. Customer notified. (appointment {appointment_id[:8]})"
    except ValueError as e:
        return f"❌ Could not approve: {e}"


def handle_reject(appointment_id: str, owner_telegram_id: int,
                  reason: str | None = None) -> str:
    try:
        appt = tools.reject_appointment(appointment_id, owner_telegram_id,
                                        reason=reason)
        tools.notify_customer_booking_decision(appt)
        return f"✅ Rejected. Customer notified. (appointment {appointment_id[:8]})"
    except ValueError as e:
        return f"❌ Could not reject: {e}"


def list_pending_for_owner() -> str:
    pend = tools.get_pending_appointments()
    if not pend:
        return "No pending appointments."
    lines = [f"Pending appointments ({len(pend)}):"]
    for a in pend:
        try:
            c = tools.get_customer(a.customer_id)
            v = tools.get_vehicle(a.vehicle_id)
            svcs = ", ".join(tools.get_service(s).name for s in a.service_ids)
            lines.append(
                f"  {a.id[:8]} | {a.preferred_date} {a.preferred_time} | "
                f"{c.name} ({v.registration}) | {svcs}"
            )
        except ValueError:
            continue
    lines.append("\nReply: /approve <id8>  or  /reject <id8>")
    return "\n".join(lines)