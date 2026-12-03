"""api/inventory.py — Inventory CRUD + low-stock."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from auth import require_owner
import tools
from db import get_records, add_record, update_record, delete_record
from schemas import InventoryItem

router = APIRouter(prefix="/api/inventory", tags=["inventory"],
                   dependencies=[Depends(require_owner)])


class InventoryIn(BaseModel):
    part_name: str
    part_number: Optional[str] = None
    quantity: int
    unit_price_inr: float
    reorder_level: int = 3
    supplier: Optional[str] = None


@router.get("")
def list_inventory():
    return [i.model_dump(mode="json") for i in get_records("inventory")]


@router.post("", status_code=201)
def create_item(body: InventoryIn):
    item = InventoryItem(**body.model_dump())
    add_record("inventory", item)
    return item.model_dump(mode="json")


@router.put("/{item_id}")
def update_item(item_id: str, body: InventoryIn):
    updated = update_record("inventory", item_id, **body.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(404, "item not found")
    return updated.model_dump(mode="json")


@router.delete("/{item_id}")
def delete_item(item_id: str):
    if not delete_record("inventory", item_id):
        raise HTTPException(404, "item not found")
    return {"deleted": item_id}


@router.get("/low-stock")
def low_stock():
    return [i.model_dump(mode="json") for i in tools.low_stock_items()]