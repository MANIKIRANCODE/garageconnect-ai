"""api/vehicles.py — CRUD for vehicles."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from auth import require_owner
import tools
from db import get_records, delete_record

router = APIRouter(prefix="/api/vehicles", tags=["vehicles"],
                   dependencies=[Depends(require_owner)])


class VehicleIn(BaseModel):
    customer_id: str
    make: str
    model: str
    year: int
    registration: str
    vin: Optional[str] = None
    mileage_km: Optional[int] = None


@router.get("")
def list_vehicles():
    return [v.model_dump(mode="json") for v in get_records("vehicles")]


@router.post("", status_code=201)
def create_vehicle(body: VehicleIn):
    try:
        v = tools.register_vehicle(**body.model_dump())
        return v.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/{vehicle_id}")
def get_vehicle(vehicle_id: str):
    try:
        return tools.get_vehicle(vehicle_id).model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.put("/{vehicle_id}")
def update_vehicle(vehicle_id: str, body: VehicleIn):
    from db import update_record
    updated = update_record("vehicles", vehicle_id, **body.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(404, "vehicle not found")
    return updated.model_dump(mode="json")


@router.delete("/{vehicle_id}")
def delete_vehicle(vehicle_id: str):
    if not delete_record("vehicles", vehicle_id):
        raise HTTPException(404, "vehicle not found")
    return {"deleted": vehicle_id}