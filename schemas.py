"""
schemas.py — Pydantic v2 models for GarageConnect AI.
All monetary values are INR (₹). All IDs are string UUIDs.
"""
from __future__ import annotations

from datetime import datetime, date, time
from enum import Enum
from typing import Literal, Optional
from uuid import uuid4

from pydantic import (
    BaseModel, Field, EmailStr, field_validator, ConfigDict,
    model_validator,
)

# ─────────────────────────────────────────────────────────
# Enums / Literals
# ─────────────────────────────────────────────────────────

class AppointmentStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class WorkOrderStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class InvoiceStatus(str, Enum):
    UNPAID = "unpaid"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"


class QuotationStatus(str, Enum):
    DRAFT = "draft"
    SENT = "sent"
    APPROVED = "approved"
    REJECTED = "rejected"


class ApprovalDecision(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"


class Intent(str, Enum):
    SERVICE_ENQUIRY = "service_enquiry"
    BOOKING_REQUEST = "booking_request"
    INVENTORY_CHECK = "inventory_check"
    GENERAL_FAQ = "general_faq"
    REPAIR_PROGRESS = "repair_progress"
    OWNER_COMMAND = "owner_command"
    UNKNOWN = "unknown"


# ─────────────────────────────────────────────────────────
# Base
# ─────────────────────────────────────────────────────────

class BaseRecord(BaseModel):
    model_config = ConfigDict(extra="ignore", use_enum_values=True)

    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_demo: bool = False

    def touch(self) -> None:
        self.updated_at = datetime.utcnow()


def _validate_phone(v: str) -> str:
    digits = "".join(c for c in v if c.isdigit())
    if len(digits) < 7 or len(digits) > 15:
        raise ValueError("phone must contain 7–15 digits")
    return v


def _validate_money(v: float) -> float:
    if v < 0:
        raise ValueError("monetary value cannot be negative")
    return round(float(v), 2)


# ─────────────────────────────────────────────────────────
# Entities
# ─────────────────────────────────────────────────────────

class Customer(BaseRecord):
    name: str = Field(min_length=1, max_length=120)
    phone: str
    email: Optional[EmailStr] = None
    telegram_id: Optional[int] = None
    notes: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return _validate_phone(v)


class Vehicle(BaseRecord):
    customer_id: str
    make: str
    model: str
    year: int = Field(ge=1950, le=2100)
    registration: str = Field(min_length=2, max_length=20)
    vin: Optional[str] = None
    mileage_km: Optional[int] = Field(default=None, ge=0)


class Service(BaseRecord):
    name: str
    description: Optional[str] = None
    price_inr: float
    duration_minutes: int = Field(ge=5)

    @field_validator("price_inr")
    @classmethod
    def _price(cls, v: float) -> float:
        return _validate_money(v)


class InventoryItem(BaseRecord):
    part_name: str
    part_number: Optional[str] = None
    quantity: int = Field(ge=0)
    unit_price_inr: float
    reorder_level: int = Field(default=3, ge=0)
    supplier: Optional[str] = None

    @field_validator("unit_price_inr")
    @classmethod
    def _price(cls, v: float) -> float:
        return _validate_money(v)

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.reorder_level


class Mechanic(BaseRecord):
    name: str
    specialization: Optional[str] = None
    phone: Optional[str] = None
    active: bool = True

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: Optional[str]) -> Optional[str]:
        return _validate_phone(v) if v else v


class Appointment(BaseRecord):
    customer_id: str
    vehicle_id: str
    service_ids: list[str] = Field(default_factory=list)
    preferred_date: date
    preferred_time: time
    status: AppointmentStatus = AppointmentStatus.PENDING
    notes: Optional[str] = None
    approval_id: Optional[str] = None

    @model_validator(mode="after")
    def _at_least_one_service(self):
        if not self.service_ids:
            raise ValueError("appointment must reference at least one service")
        return self


class BookingRequest(BaseModel):
    """Transient payload collected by the Booking Agent before persisting."""
    customer_id: Optional[str] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    vehicle_id: Optional[str] = None
    vehicle_registration: Optional[str] = None
    service_ids: list[str] = Field(default_factory=list)
    preferred_date: Optional[date] = None
    preferred_time: Optional[time] = None
    notes: Optional[str] = None

    def is_complete(self) -> bool:
        return bool(
            (self.customer_id or (self.customer_name and self.customer_phone))
            and (self.vehicle_id or self.vehicle_registration)
            and self.service_ids
            and self.preferred_date
            and self.preferred_time
        )


class WorkOrder(BaseRecord):
    appointment_id: str
    vehicle_id: str
    mechanic_id: Optional[str] = None
    status: WorkOrderStatus = WorkOrderStatus.OPEN
    progress_notes: list[str] = Field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class Quotation(BaseRecord):
    appointment_id: str
    line_items: list[dict] = Field(default_factory=list)  # {desc, qty, unit_price}
    total_inr: float = 0.0
    status: QuotationStatus = QuotationStatus.DRAFT

    @field_validator("total_inr")
    @classmethod
    def _total(cls, v: float) -> float:
        return _validate_money(v)


class Invoice(BaseRecord):
    quotation_id: Optional[str] = None
    appointment_id: Optional[str] = None
    line_items: list[dict] = Field(default_factory=list)
    total_inr: float = 0.0
    paid_inr: float = 0.0
    status: InvoiceStatus = InvoiceStatus.UNPAID

    @field_validator("total_inr", "paid_inr")
    @classmethod
    def _money(cls, v: float) -> float:
        return _validate_money(v)

    @model_validator(mode="after")
    def _paid_le_total(self):
        if self.paid_inr > self.total_inr + 0.01:
            raise ValueError("paid_inr cannot exceed total_inr")
        return self


class OwnerApproval(BaseRecord):
    appointment_id: str
    decision: ApprovalDecision
    decided_by_telegram_id: int
    reason: Optional[str] = None


class AgentDecision(BaseModel):
    intent: Intent
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    target_agent: Optional[str] = None
    rationale: Optional[str] = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict = Field(default_factory=dict)


class Notification(BaseRecord):
    recipient: Literal["customer", "owner"]
    channel: Literal["telegram", "api"] = "telegram"
    telegram_id: Optional[int] = None
    message: str
    delivered: bool = False
    error: Optional[str] = None


# ─────────────────────────────────────────────────────────
# Collections registry (used by db.py)
# ─────────────────────────────────────────────────────────

COLLECTIONS = {
    "customers": Customer,
    "vehicles": Vehicle,
    "services": Service,
    "appointments": Appointment,
    "inventory": InventoryItem,
    "mechanics": Mechanic,
    "work_orders": WorkOrder,
    "quotations": Quotation,
    "invoices": Invoice,
    "service_history": WorkOrder,  # historical completed work orders
    "customer_conversations": ChatMessage,
    "notifications": Notification,
    "owner_approvals": OwnerApproval,
}