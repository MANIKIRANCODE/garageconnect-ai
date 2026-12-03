"""Tests for Pydantic v2 validation."""
import pytest
from datetime import date, time
from pydantic import ValidationError

from schemas import (
    Customer, Service, Appointment, Invoice, InventoryItem,
    AppointmentStatus,
)


def test_customer_valid_phone():
    c = Customer(name="A", phone="+919876543210")
    assert c.phone == "+919876543210"


def test_customer_invalid_phone():
    with pytest.raises(ValidationError):
        Customer(name="A", phone="123")


def test_customer_invalid_email():
    with pytest.raises(ValidationError):
        Customer(name="A", phone="+919876543210", email="not-an-email")


def test_service_negative_price_rejected():
    with pytest.raises(ValidationError):
        Service(name="X", price_inr=-1, duration_minutes=30)


def test_appointment_requires_service():
    with pytest.raises(ValidationError):
        Appointment(customer_id="c1", vehicle_id="v1", service_ids=[],
                    preferred_date=date.today(), preferred_time=time(10))


def test_invoice_paid_le_total():
    with pytest.raises(ValidationError):
        Invoice(total_inr=100, paid_inr=150)


def test_inventory_low_stock_flag():
    i = InventoryItem(part_name="X", quantity=1, unit_price_inr=100,
                      reorder_level=3)
    assert i.is_low_stock is True


def test_appointment_status_enum():
    a = Appointment(customer_id="c", vehicle_id="v", service_ids=["s"],
                    preferred_date=date.today(), preferred_time=time(10))
    assert a.status == AppointmentStatus.PENDING