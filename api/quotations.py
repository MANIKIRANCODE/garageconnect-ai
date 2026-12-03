"""api/quotations.py — Quotation lifecycle."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from auth import require_owner
import tools
from db import get_records

router = APIRouter(prefix="/api/quotations", tags=["quotations"],
                   dependencies=[Depends(require_owner)])


class QuotationIn(BaseModel):
    appointment_id: str


@router.get("")
def list_quotations():
    return [q.model_dump(mode="json") for q in get_records("quotations")]


@router.post("", status_code=201)
def create_quotation(body: QuotationIn):
    try:
        q = tools.generate_quotation(body.appointment_id)
        return q.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{quotation_id}/approve")
def approve_quotation(quotation_id: str):
    try:
        q = tools.approve_quotation(quotation_id)
        return q.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(404, str(e))