"""api/appointments.py — Appointments, approve/reject (owner-only)."""
from datetime import date, time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from auth import require_owner
from config import settings
import tools
from db import get_records

router = APIRouter(prefix="/api/appointments", tags=["appointments"],
                   dependencies=[Depends(require_owner)])


class AppointmentIn(BaseModel):
    customer_id: str
    vehicle_id: str
    service_ids: list[str]
    preferred_date: date
    preferred_time: time
    notes: Optional[str] = None


@router.get("")
def list_appointments(status: Optional[str] = None):
    rows = get_records("appointments")
    if status:
        rows = [a for a in rows if a.status == status]
    return [a.model_dump(mode="json") for a in rows]


@router.post("", status_code=201)
def create_appointment(body: AppointmentIn):
    try:
        a = tools.create_appointment_request(**body.model_dump())
        return a.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/{appointment_id}")
def get_appointment(appointment_id: str):
    try:
        return tools.get_appointment(appointment_id).model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.put("/{appointment_id}")
def update_appointment(appointment_id: str, body: AppointmentIn):
    from db import update_record
    updated = update_record("appointments", appointment_id,
                            **body.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(404, "appointment not found")
    return updated.model_dump(mode="json")


@router.post("/{appointment_id}/approve")
def approve(appointment_id: str):
    try:
        a = tools.approve_appointment(appointment_id, settings.owner_telegram_id)
        tools.notify_customer_booking_decision(a)
        return a.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{appointment_id}/reject")
def reject(appointment_id: str):
    try:
        a = tools.reject_appointment(appointment_id, settings.owner_telegram_id)
        tools.notify_customer_booking_decision(a)
        return a.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))