"""
agents/supervisor.py — LangGraph supervisor that routes by intent.

The supervisor does NOT answer questions. It only classifies intent and
routes. Specialist agents do the actual work.
"""
from __future__ import annotations

import logging
from typing import TypedDict, Annotated, Literal
import operator

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END

from config import settings
from schemas import Intent

log = logging.getLogger(__name__)


class GraphState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    intent: str
    reply: str
    telegram_id: int


_INTENT_PROMPT = """You are the supervisor of a garage management system.
Classify the customer's message into exactly one intent:

- service_enquiry   : asking about services, prices, durations, what's offered
- booking_request   : wants to book an appointment / schedule a visit
- inventory_check   : asking about spare parts availability or stock
- repair_progress   : asking about status of an existing repair / appointment
- general_faq       : hours, location, policies, general questions
- unknown           : anything else

Reply with ONLY the intent keyword, nothing else. No punctuation, no explanation."""


def _get_llm() -> ChatGroq:
    if not settings.llm_configured():
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to .env before running agents."
        )
    return ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0,
    )


def classify_intent(user_text: str) -> Intent:
    """Standalone helper (used by tests). Returns an Intent enum."""
    llm = _get_llm()
    resp = llm.invoke([
        SystemMessage(content=_INTENT_PROMPT),
        HumanMessage(content=user_text),
    ])
    raw = (resp.content or "").strip().lower().split()[0] if resp.content else ""
    raw = raw.strip(".,!?:;")
    try:
        return Intent(raw)
    except ValueError:
        log.warning("supervisor: unrecognised intent %r, defaulting to unknown", raw)
        return Intent.UNKNOWN


def supervisor_node(state: GraphState) -> dict:
    last = state["messages"][-1]
    text = last.content if hasattr(last, "content") else str(last)
    intent = classify_intent(text)
    log.info("supervisor routed intent=%s", intent.value)
    return {"intent": intent.value}


def route(state: GraphState) -> Literal[
    "service", "booking", "inventory", "progress", "faq", "fallback"
]:
    intent = state.get("intent", "unknown")
    return {
        "service_enquiry":  "service",
        "booking_request":  "booking",
        "inventory_check":  "inventory",
        "repair_progress":  "progress",
        "general_faq":      "faq",
    }.get(intent, "fallback")


def fallback_node(state: GraphState) -> dict:
    return {
        "reply": (
            "I can help with services & prices, booking appointments, "
            "spare-parts availability, or checking repair status. "
            "What would you like to know?"
        )
    }