"""
tools.py — Database-backed business tools for GarageConnect AI agents.

Every function here reads/writes real ChromaDB data via db.py.
Agents must never invent results — they call these tools.

Reference validation (ChromaDB has no foreign keys) is enforced here.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, time
from typing import Any, Optional

from db import (
    add_record, get_record, get_records, update_record, delete_record,
    count_records, get_dashboard_metrics,
)
from schemas import (
    Customer, Vehicle, Service, InventoryItem, Mechanic, Appointment,
    WorkOrder, Quotation, Invoice, OwnerApproval, Notification,
    AppointmentStatus, WorkOrderStatus, InvoiceStatus, QuotationStatus,
    ApprovalDecision,
)

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
# Internal helpers (reference validation)
# ─────────────────────────────────────────────────────────

def _require(collection: str, record_id: str, label: str):
    rec = get_record(collection, record_id)
    if rec is None:
        raise ValueError(f"{label} not found: {record_id}")
    return rec


def _find_one(collection: str, **match) -> Optional[Any]:
    """First record whose fields all equal the given values."""
    for rec in get_records(collection):
        data = rec.model_dump()
        if all(data.get(k) == v for k, v in match.items()):
            return rec
    return None


# ─────────────────────────────────────────────────────────
# CUSTOMER TOOLS
# ─────────────────────────────────────────────────────────

def add_customer(name: str, phone: str, email: Optional[str] = None,
                 telegram_id: Optional[int] = None) -> Customer:
    existing = _find_one("customers", phone=phone)
    if existing:
        log.info("add_customer: duplicate phone %s -> returning existing", phone)
        return existing
    c = Customer(name=name, phone=phone, email=email, telegram_id=telegram_id)
    add_record("customers", c)
    log.info("Customer created: %s (%s)", c.name, c.id)
    return c


def search_customer(query: str) -> list[Customer]:
    q = query.strip().lower()
    out = []
    for c in get_records("customers"):
        if q in c.name.lower() or q in c.phone:
            out.append(c)
    return out


def get_customer(customer_id: str) -> Customer:
    return _require("customers", customer_id, "customer")


def get_customer_by_telegram(telegram_id: int) -> Optional[Customer]:
    return _find_one("customers", telegram_id=telegram_id)


def update_customer(customer_id: str, **fields) -> Customer:
    _require("customers", customer_id, "customer")
    updated = update_record("customers", customer_id, **fields)
    return updated


def get_customer_history(customer_id: str) -> dict:
    _require("customers", customer_id, "customer")
    vehicles = [v for v in get_records("vehicles") if v.customer_id == customer_id]
    appts = [a for a in get_records("appointments") if a.customer_id == customer_id]
    invoices = [
        i for i in get_records("invoices")
        if any(a.id == i.appointment_id for a in appts)
    ]
    return {
        "customer_id": customer_id,
        "vehicles": [v.model_dump(mode="json") for v in vehicles],
        "appointments": [a.model_dump(mode="json") for a in appts],
        "invoices": [i.model_dump(mode="json") for i in invoices],
    }


# ─────────────────────────────────────────────────────────
# VEHICLE TOOLS
# ─────────────────────────────────────────────────────────

def register_vehicle(customer_id: str, make: str, model: str, year: int,
                     registration: str, vin: Optional[str] = None,
                     mileage_km: Optional[int] = None) -> Vehicle:
    _require("customers", customer_id, "customer")
    existing = _find_one("vehicles", registration=registration)
    if existing:
        if existing.customer_id == customer_id:
            return existing
        raise ValueError(f"vehicle registration {registration} belongs to another customer")
    v = Vehicle(customer_id=customer_id, make=make, model=model, year=year,
                registration=registration, vin=vin, mileage_km=mileage_km)
    add_record("vehicles", v)
    log.info("Vehicle registered: %s %s (%s)", make, model, registration)
    return v


def search_vehicle(query: str) -> list[Vehicle]:
    q = query.strip().lower()
    return [
        v for v in get_records("vehicles")
        if q in v.registration.lower() or q in v.make.lower() or q in v.model.lower()
    ]


def get_vehicle(vehicle_id: str) -> Vehicle:
    return _require("vehicles", vehicle_id, "vehicle")


def get_vehicle_history(vehicle_id: str) -> list[dict]:
    _require("vehicles", vehicle_id, "vehicle")
    appts = [a for a in get_records("appointments") if a.vehicle_id == vehicle_id]
    return [a.model_dump(mode="json") for a in appts]


# ─────────────────────────────────────────────────────────
# BOOKING / APPOINTMENT TOOLS
# ─────────────────────────────────────────────────────────

def check_appointment_constraints(preferred_date: date,
                                  preferred_time: time) -> dict:
    """Business rule: no more than 3 appointments per day; business hours 9–18."""
    if preferred_date < date.today():
        return {"ok": False, "reason": "date is in the past"}
    if not (9 <= preferred_time.hour < 18):
        return {"ok": False, "reason": "business hours are 09:00–18:00"}
    same_day = [
        a for a in get_records("appointments")
        if a.preferred_date == preferred_date
        and a.status in (AppointmentStatus.PENDING, AppointmentStatus.APPROVED,
                         AppointmentStatus.IN_PROGRESS)
    ]
    if len(same_day) >= 3:
        return {"ok": False, "reason": "day is fully booked (max 3/day)"}
    return {"ok": True, "existing_on_day": len(same_day)}


def create_appointment_request(customer_id: str, vehicle_id: str,
                               service_ids: list[str], preferred_date: date,
                               preferred_time: time,
                               notes: Optional[str] = None) -> Appointment:
    _require("customers", customer_id, "customer")
    vehicle = get_vehicle(vehicle_id)
    if vehicle.customer_id != customer_id:
        raise ValueError("vehicle does not belong to this customer")
    for sid in service_ids:
        _require("services", sid, "service")

    constraint = check_appointment_constraints(preferred_date, preferred_time)
    if not constraint["ok"]:
        raise ValueError(f"booking constraint failed: {constraint['reason']}")

    appt = Appointment(
        customer_id=customer_id, vehicle_id=vehicle_id,
        service_ids=service_ids, preferred_date=preferred_date,
        preferred_time=preferred_time, status=AppointmentStatus.PENDING,
        notes=notes,
    )
    add_record("appointments", appt)
    log.info("Appointment PENDING created: %s", appt.id)
    return appt


def get_appointment(appointment_id: str) -> Appointment:
    return _require("appointments", appointment_id, "appointment")


def get_customer_appointments(customer_id: str) -> list[Appointment]:
    return [a for a in get_records("appointments") if a.customer_id == customer_id]


def get_pending_appointments() -> list[Appointment]:
    return [a for a in get_records("appointments")
            if a.status == AppointmentStatus.PENDING]


def update_appointment_status(appointment_id: str,
                              status: AppointmentStatus) -> Appointment:
    _require("appointments", appointment_id, "appointment")
    return update_record("appointments", appointment_id, status=status)


def approve_appointment(appointment_id: str, owner_telegram_id: int,
                        reason: Optional[str] = None) -> Appointment:
    """Owner-only. Records an OwnerApproval and flips the appointment."""
    appt = get_appointment(appointment_id)
    if appt.status != AppointmentStatus.PENDING:
        raise ValueError(f"cannot approve appointment in status {appt.status}")

    approval = OwnerApproval(
        appointment_id=appointment_id, decision=ApprovalDecision.APPROVED,
        decided_by_telegram_id=owner_telegram_id, reason=reason,
    )
    add_record("owner_approvals", approval)
    updated = update_record("appointments", appointment_id,
                            status=AppointmentStatus.APPROVED,
                            approval_id=approval.id)
    log.info("Appointment APPROVED: %s by owner %s", appointment_id, owner_telegram_id)
    return updated


def reject_appointment(appointment_id: str, owner_telegram_id: int,
                       reason: Optional[str] = None) -> Appointment:
    appt = get_appointment(appointment_id)
    if appt.status != AppointmentStatus.PENDING:
        raise ValueError(f"cannot reject appointment in status {appt.status}")

    approval = OwnerApproval(
        appointment_id=appointment_id, decision=ApprovalDecision.REJECTED,
        decided_by_telegram_id=owner_telegram_id, reason=reason,
    )
    add_record("owner_approvals", approval)
    updated = update_record("appointments", appointment_id,
                            status=AppointmentStatus.REJECTED,
                            approval_id=approval.id)
    log.info("Appointment REJECTED: %s by owner %s", appointment_id, owner_telegram_id)
    return updated


# ─────────────────────────────────────────────────────────
# INVENTORY TOOLS
# ─────────────────────────────────────────────────────────

def search_parts(query: str) -> list[InventoryItem]:
    q = query.strip().lower()
    return [
        i for i in get_records("inventory")
        if q in i.part_name.lower() or (i.part_number and q in i.part_number.lower())
    ]


def check_stock(part_name: str) -> dict:
    matches = search_parts(part_name)
    if not matches:
        return {"found": False, "part_name": part_name, "quantity": 0}
    item = matches[0]
    return {
        "found": True,
        "part_name": item.part_name,
        "part_id": item.id,
        "quantity": item.quantity,
        "unit_price_inr": item.unit_price_inr,
        "low_stock": item.is_low_stock,
    }


def update_stock(item_id: str, delta: int) -> InventoryItem:
    item = _require("inventory", item_id, "inventory item")
    new_qty = item.quantity + delta
    if new_qty < 0:
        raise ValueError("stock cannot go negative")
    updated = update_record("inventory", item_id, quantity=new_qty)
    log.info("Stock updated %s: %d -> %d", item.part_name, item.quantity, new_qty)
    return updated


def low_stock_items() -> list[InventoryItem]:
    return [i for i in get_records("inventory") if i.is_low_stock]


def reorder_alerts() -> list[dict]:
    return [
        {"part_id": i.id, "part_name": i.part_name, "quantity": i.quantity,
         "reorder_level": i.reorder_level,
         "suggested_order_qty": i.reorder_level * 2 - i.quantity}
        for i in low_stock_items()
    ]


# ─────────────────────────────────────────────────────────
# SERVICE TOOLS
# ─────────────────────────────────────────────────────────

def get_services() -> list[Service]:
    return get_records("services")


def get_service(service_id: str) -> Service:
    return _require("services", service_id, "service")


def find_service_by_name(name: str) -> Optional[Service]:
    q = name.strip().lower()
    for s in get_services():
        if q in s.name.lower():
            return s
    return None


def get_service_price(name_or_id: str) -> dict:
    svc = get_service(name_or_id) if len(name_or_id) == 36 else find_service_by_name(name_or_id)
    if svc is None:
        raise ValueError(f"service not found: {name_or_id}")
    return {"service": svc.name, "price_inr": svc.price_inr,
            "duration_minutes": svc.duration_minutes}


def create_preliminary_quotation(service_ids: list[str]) -> dict:
    lines = []
    total = 0.0
    for sid in service_ids:
        svc = get_service(sid)
        lines.append({"desc": svc.name, "qty": 1, "unit_price": svc.price_inr})
        total += svc.price_inr
    return {"line_items": lines, "total_inr": round(total, 2)}


# ─────────────────────────────────────────────────────────
# OPERATIONS TOOLS
# ─────────────────────────────────────────────────────────

def create_work_order(appointment_id: str) -> WorkOrder:
    appt = get_appointment(appointment_id)
    if appt.status != AppointmentStatus.APPROVED:
        raise ValueError("work order requires an APPROVED appointment")
    wo = WorkOrder(appointment_id=appointment_id, vehicle_id=appt.vehicle_id,
                   status=WorkOrderStatus.OPEN, started_at=datetime.utcnow())
    add_record("work_orders", wo)
    log.info("Work order created for appointment %s", appointment_id)
    return wo


def assign_mechanic(work_order_id: str, mechanic_id: str) -> WorkOrder:
    _require("work_orders", work_order_id, "work order")
    _require("mechanics", mechanic_id, "mechanic")
    return update_record("work_orders", work_order_id, mechanic_id=mechanic_id)


def update_work_progress(work_order_id: str, note: str) -> WorkOrder:
    wo = _require("work_orders", work_order_id, "work order")
    notes = list(wo.progress_notes) + [f"{datetime.utcnow().isoformat()}: {note}"]
    return update_record("work_orders", work_order_id, progress_notes=notes,
                         status=WorkOrderStatus.IN_PROGRESS)


def record_repair_note(work_order_id: str, note: str) -> WorkOrder:
    return update_work_progress(work_order_id, note)


def complete_work_order(work_order_id: str) -> WorkOrder:
    wo = _require("work_orders", work_order_id, "work order")
    updated = update_record("work_orders", work_order_id,
                            status=WorkOrderStatus.COMPLETED,
                            completed_at=datetime.utcnow())
    update_record("appointments", wo.appointment_id,
                  status=AppointmentStatus.COMPLETED)
    log.info("Work order completed: %s", work_order_id)
    return updated


# ─────────────────────────────────────────────────────────
# FINANCIAL TOOLS
# ─────────────────────────────────────────────────────────

def generate_quotation(appointment_id: str) -> Quotation:
    appt = get_appointment(appointment_id)
    prelim = create_preliminary_quotation(appt.service_ids)
    q = Quotation(appointment_id=appointment_id,
                  line_items=prelim["line_items"],
                  total_inr=prelim["total_inr"],
                  status=QuotationStatus.SENT)
    add_record("quotations", q)
    log.info("Quotation generated: %s (₹%.2f)", q.id, q.total_inr)
    return q


def approve_quotation(quotation_id: str) -> Quotation:
    _require("quotations", quotation_id, "quotation")
    return update_record("quotations", quotation_id,
                         status=QuotationStatus.APPROVED)


def generate_invoice(quotation_id: str) -> Invoice:
    q = _require("quotations", quotation_id, "quotation")
    inv = Invoice(quotation_id=quotation_id, appointment_id=q.appointment_id,
                  line_items=q.line_items, total_inr=q.total_inr,
                  status=InvoiceStatus.UNPAID)
    add_record("invoices", inv)
    log.info("Invoice generated: %s (₹%.2f)", inv.id, inv.total_inr)
    return inv


def record_payment(invoice_id: str, amount: float) -> Invoice:
    inv = _require("invoices", invoice_id, "invoice")
    new_paid = round(inv.paid_inr + amount, 2)
    if new_paid > inv.total_inr + 0.01:
        raise ValueError("payment exceeds invoice total")
    status = (InvoiceStatus.PAID if new_paid >= inv.total_inr - 0.01
              else InvoiceStatus.PARTIALLY_PAID)
    return update_record("invoices", invoice_id, paid_inr=new_paid, status=status)


def revenue_summary() -> dict:
    invoices = get_records("invoices")
    total = round(sum(i.total_inr for i in invoices), 2)
    paid = round(sum(i.paid_inr for i in invoices), 2)
    return {
        "invoices": len(invoices),
        "total_invoiced_inr": total,
        "total_collected_inr": paid,
        "outstanding_inr": round(total - paid, 2),
    }


# ─────────────────────────────────────────────────────────
# NOTIFICATION TOOLS
# ─────────────────────────────────────────────────────────

_telegram_sender = None


def set_telegram_sender(fn):
    """Injected by bot.py at startup: fn(chat_id: int, text: str) -> None."""
    global _telegram_sender
    _telegram_sender = fn


def _send_telegram(chat_id: int, text: str) -> bool:
    if _telegram_sender is None:
        log.warning("Telegram sender not configured; notification skipped")
        return False
    try:
        _telegram_sender(chat_id, text)
        return True
    except Exception as e:  # noqa: BLE001
        log.error("Telegram send failed: %s", e)
        return False


def notify_customer(telegram_id: int, message: str) -> Notification:
    delivered = _send_telegram(telegram_id, message)
    n = Notification(recipient="customer", telegram_id=telegram_id,
                     message=message, delivered=delivered)
    add_record("notifications", n)
    return n


def notify_owner(owner_telegram_id: int, message: str) -> Notification:
    delivered = _send_telegram(owner_telegram_id, message)
    n = Notification(recipient="owner", telegram_id=owner_telegram_id,
                     message=message, delivered=delivered)
    add_record("notifications", n)
    return n


def notify_owner_pending_approval(owner_telegram_id: int,
                                  appointment: Appointment) -> Notification:
    cust = get_customer(appointment.customer_id)
    veh = get_vehicle(appointment.vehicle_id)
    svcs = ", ".join(get_service(s).name for s in appointment.service_ids)
    msg = (
        f"🔔 Pending approval\n"
        f"Appointment: {appointment.id}\n"
        f"Customer: {cust.name} ({cust.phone})\n"
        f"Vehicle: {veh.make} {veh.model} ({veh.registration})\n"
        f"Service: {svcs}\n"
        f"Date: {appointment.preferred_date} {appointment.preferred_time}\n\n"
        f"Reply: /approve {appointment.id}  or  /reject {appointment.id}"
    )
    return notify_owner(owner_telegram_id, msg)


def notify_customer_booking_decision(appointment: Appointment) -> Notification:
    cust = get_customer(appointment.customer_id)
    if cust.telegram_id is None:
        log.warning("Customer %s has no telegram_id; cannot notify", cust.id)
        return Notification(recipient="customer", message="(no telegram id)",
                            delivered=False)
    if appointment.status == AppointmentStatus.APPROVED:
        msg = (f"✅ Your appointment on {appointment.preferred_date} "
               f"at {appointment.preferred_time} is APPROVED.")
    else:
        msg = (f"❌ Your appointment on {appointment.preferred_date} "
               f"at {appointment.preferred_time} was REJECTED.")
    return notify_customer(cust.telegram_id, msg)


def notify_customer_progress(work_order_id: str, note: str) -> Notification:
    wo = get_work_order(work_order_id)
    appt = get_appointment(wo.appointment_id)
    cust = get_customer(appt.customer_id)
    if cust.telegram_id is None:
        return Notification(recipient="customer", message="(no telegram id)",
                            delivered=False)
    return notify_customer(cust.telegram_id, f"🔧 Repair update: {note}")


def get_work_order(work_order_id: str) -> WorkOrder:
    return _require("work_orders", work_order_id, "work order")


# ─────────────────────────────────────────────────────────
# ANALYTICS HELPERS (used by retention agent + API)
# ─────────────────────────────────────────────────────────

def popular_services(limit: int = 5) -> list[dict]:
    counts: dict[str, int] = {}
    for a in get_records("appointments"):
        for sid in a.service_ids:
            counts[sid] = counts.get(sid, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:limit]
    out = []
    for sid, n in ranked:
        try:
            svc = get_service(sid)
            out.append({"service": svc.name, "bookings": n})
        except ValueError:
            continue
    return out


def booking_conversion() -> dict:
    appts = get_records("appointments")
    total = len(appts)
    approved = sum(1 for a in appts if a.status in
                   (AppointmentStatus.APPROVED, AppointmentStatus.IN_PROGRESS,
                    AppointmentStatus.COMPLETED))
    return {"total": total, "approved": approved,
            "conversion_rate": round(approved / total, 3) if total else 0.0}


def returning_customers() -> list[dict]:
    by_cust: dict[str, int] = {}
    for a in get_records("appointments"):
        by_cust[a.customer_id] = by_cust.get(a.customer_id, 0) + 1
    out = []
    for cid, n in by_cust.items():
        if n >= 2:
            try:
                c = get_customer(cid)
                out.append({"customer": c.name, "appointments": n})
            except ValueError:
                continue
    return out

def get_garage_info() -> dict:
    """Return the single garage-info record (hours, address, policies)."""
    from db import _col
    import json as _json
    res = _col("customer_conversations").get(ids=["garage_info"])
    docs = res.get("documents") or []
    if not docs:
        return {}
    return _json.loads(docs[0])