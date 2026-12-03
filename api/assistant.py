"""api/assistant.py — Chat with the multi-agent graph + history."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from auth import require_owner
from team import run_agent

router = APIRouter(prefix="/api/assistant", tags=["assistant"],
                   dependencies=[Depends(require_owner)])


class ChatIn(BaseModel):
    message: str
    telegram_id: int = 0


@router.post("/chat")
def chat(body: ChatIn):
    result = run_agent(body.message, telegram_id=body.telegram_id)
    return result


@router.get("/history")
def history():
    from db import get_records
    return [m.model_dump(mode="json") for m in get_records("customer_conversations")]