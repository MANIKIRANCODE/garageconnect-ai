"""api/customers.py — CRUD for customers."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional

from auth import require_owner
import tools
from db import get_records, delete_record

router = APIRouter(prefix="/api/customers", tags=["customers"],
                   dependencies=[Depends(require_owner)])


class CustomerIn(BaseModel):
    name: str
    phone: str
    email: Optional[EmailStr] = None
    telegram_id: Optional[int] = None


@router.get("")
def list_customers():
    return [c.model_dump(mode="json") for c in get_records("customers")]


@router.post("", status_code=201)
def create_customer(body: CustomerIn):
    c = tools.add_customer(name=body.name, phone=body.phone,
                           email=body.email, telegram_id=body.telegram_id)
    return c.model_dump(mode="json")


@router.get("/{customer_id}")
def get_customer(customer_id: str):
    try:
        return tools.get_customer(customer_id).model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.put("/{customer_id}")
def update_customer(customer_id: str, body: CustomerIn):
    try:
        c = tools.update_customer(customer_id, **body.model_dump(exclude_unset=True))
        return c.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.delete("/{customer_id}")
def delete_customer(customer_id: str):
    if not delete_record("customers", customer_id):
        raise HTTPException(404, "customer not found")
    return {"deleted": customer_id}