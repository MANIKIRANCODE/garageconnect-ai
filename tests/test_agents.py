"""Tests for supervisor intent classification."""
import pytest
from agents.supervisor import classify_intent
from config import settings
from schemas import Intent


pytestmark = pytest.mark.skipif(
    not settings.llm_configured(),
    reason="GROQ_API_KEY not set",
)


def test_intent_service_enquiry():
    assert classify_intent("how much is an oil change?") == Intent.SERVICE_ENQUIRY


def test_intent_booking():
    assert classify_intent("I want to book an appointment") == Intent.BOOKING_REQUEST


def test_intent_inventory():
    assert classify_intent("do you have brake pads?") == Intent.INVENTORY_CHECK


def test_intent_faq():
    assert classify_intent("what are your opening hours?") == Intent.GENERAL_FAQ


def test_intent_progress():
    assert classify_intent("what's the status of my repair?") == Intent.REPAIR_PROGRESS