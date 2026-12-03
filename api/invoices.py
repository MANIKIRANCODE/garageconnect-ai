"""api/invoices.py — Invoices + payments."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import require_owner
import tools
from db import get_records

router = APIRouter(prefix="/api/invoices", tags=["invoices"],
                   dependencies=[Depends(require_owner)])


class InvoiceIn(BaseModel):
    quotation_id: str


class PaymentIn(BaseModel):
    amount: float


@router.get("")
def list_invoices():
    return [i.model_dump(mode="json") for i in get_records("invoices")]


@router.post("", status_code=201)
def create_invoice(body: InvoiceIn):
    try:
        inv = tools.generate_invoice(body.quotation_id)
        return inv.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.put("/{invoice_id}")
def record_payment(invoice_id: str, body: PaymentIn):
    try:
        inv = tools.record_payment(invoice_id, body.amount)
        return inv.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))