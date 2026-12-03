"""api/work_orders.py — Work order lifecycle."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from auth import require_owner
import tools
from db import get_records, update_record
from schemas import WorkOrderStatus

router = APIRouter(prefix="/api/work-orders", tags=["work-orders"],
                   dependencies=[Depends(require_owner)])


class WorkOrderIn(BaseModel):
    appointment_id: str


class WorkOrderUpdate(BaseModel):
    mechanic_id: Optional[str] = None
    status: Optional[WorkOrderStatus] = None
    progress_note: Optional[str] = None


@router.get("")
def list_work_orders():
    return [w.model_dump(mode="json") for w in get_records("work_orders")]


@router.post("", status_code=201)
def create_work_order(body: WorkOrderIn):
    try:
        wo = tools.create_work_order(body.appointment_id)
        return wo.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.put("/{work_order_id}")
def update_work_order(work_order_id: str, body: WorkOrderUpdate):
    try:
        if body.mechanic_id:
            tools.assign_mechanic(work_order_id, body.mechanic_id)
        if body.progress_note:
            tools.update_work_progress(work_order_id, body.progress_note)
        if body.status:
            update_record("work_orders", work_order_id, status=body.status)
        wo = get_records("work_orders")
        match = next((w for w in wo if w.id == work_order_id), None)
        if not match:
            raise HTTPException(404, "work order not found")
        return match.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))