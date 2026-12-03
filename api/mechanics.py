"""api/mechanics.py — Mechanic CRUD."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from auth import require_owner
from db import get_records, add_record, update_record, delete_record
from schemas import Mechanic

router = APIRouter(prefix="/api/mechanics", tags=["mechanics"],
                   dependencies=[Depends(require_owner)])


class MechanicIn(BaseModel):
    name: str
    specialization: Optional[str] = None
    phone: Optional[str] = None
    active: bool = True


@router.get("")
def list_mechanics():
    return [m.model_dump(mode="json") for m in get_records("mechanics")]


@router.post("", status_code=201)
def create_mechanic(body: MechanicIn):
    m = Mechanic(**body.model_dump())
    add_record("mechanics", m)
    return m.model_dump(mode="json")


@router.put("/{mechanic_id}")
def update_mechanic(mechanic_id: str, body: MechanicIn):
    updated = update_record("mechanics", mechanic_id, **body.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(404, "mechanic not found")
    return updated.model_dump(mode="json")


@router.delete("/{mechanic_id}")
def delete_mechanic(mechanic_id: str):
    if not delete_record("mechanics", mechanic_id):
        raise HTTPException(404, "mechanic not found")
    return {"deleted": mechanic_id}