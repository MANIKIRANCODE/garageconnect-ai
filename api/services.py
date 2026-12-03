"""api/services.py — Service catalogue CRUD."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from auth import require_owner
from db import get_records, add_record, update_record, delete_record
from schemas import Service

router = APIRouter(prefix="/api/services", tags=["services"],
                   dependencies=[Depends(require_owner)])


class ServiceIn(BaseModel):
    name: str
    description: Optional[str] = None
    price_inr: float
    duration_minutes: int


@router.get("")
def list_services():
    return [s.model_dump(mode="json") for s in get_records("services")]


@router.post("", status_code=201)
def create_service(body: ServiceIn):
    s = Service(**body.model_dump())
    add_record("services", s)
    return s.model_dump(mode="json")


@router.put("/{service_id}")
def update_service(service_id: str, body: ServiceIn):
    updated = update_record("services", service_id, **body.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(404, "service not found")
    return updated.model_dump(mode="json")


@router.delete("/{service_id}")
def delete_service(service_id: str):
    if not delete_record("services", service_id):
        raise HTTPException(404, "service not found")
    return {"deleted": service_id}