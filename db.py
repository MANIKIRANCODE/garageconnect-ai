"""
db.py — ChromaDB persistence layer.

CHROMADB LIMITATIONS (per spec, must be documented):
  * No foreign keys / referential integrity. We validate references
    in application code (see tools.py).
  * No multi-record transactions. Concurrent writes can interleave.
  * No SQL joins. Related records are fetched via secondary lookups.
  * Metadata is flat scalars only (str/int/float/bool). Complex fields
    live inside the JSON document and are not queryable by Chroma.
For production financial operations (invoices/payments) migrate to
PostgreSQL once concurrency matters.

Run `python db.py` to initialise + seed demo data.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Iterable, Optional, Type

import chromadb
from chromadb.config import Settings as ChromaSettings

from config import settings
from schemas import (
    COLLECTIONS, BaseRecord, Customer, Vehicle, Service, InventoryItem,
    Mechanic, Appointment, WorkOrder, Quotation, Invoice, Notification,
    AppointmentStatus, WorkOrderStatus,
)

log = logging.getLogger(__name__)

_client: Optional[chromadb.PersistentClient] = None


# ─────────────────────────────────────────────────────────
# Client / init
# ─────────────────────────────────────────────────────────

def get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=str(settings.chroma_dir),
            settings=ChromaSettings(anonymized_telemetry=False, allow_reset=True),
        )
        log.info("ChromaDB persistent client at %s", settings.chroma_dir)
    return _client


def init_db() -> None:
    """Create all collections idempotently."""
    client = get_client()
    existing = {c.name for c in client.list_collections()}
    for name in COLLECTIONS:
        if name not in existing:
            client.create_collection(name=name, metadata={"hnsw:space": "cosine"})
            log.info("Created collection: %s", name)
        else:
            log.debug("Collection exists: %s", name)


def _col(name: str):
    if name not in COLLECTIONS:
        raise ValueError(f"unknown collection: {name}")
    return get_client().get_or_create_collection(
        name=name, metadata={"hnsw:space": "cosine"}
    )


# ─────────────────────────────────────────────────────────
# Serialisation helpers
# ─────────────────────────────────────────────────────────

def _model_to_doc(model: BaseRecord) -> tuple[str, str, dict]:
    """Return (id, json_document, flat_metadata)."""
    payload = model.model_dump(mode="json")
    rid = payload["id"]
    meta: dict[str, Any] = {"is_demo": bool(payload.get("is_demo", False))}
    for k, v in payload.items():
        if isinstance(v, (str, int, float, bool)) and k != "id":
            meta[k] = v
    return rid, json.dumps(payload), meta


def _doc_to_model(model_cls: Type[BaseRecord], document: str) -> BaseRecord:
    return model_cls.model_validate(json.loads(document))


# ─────────────────────────────────────────────────────────
# CRUD
# ─────────────────────────────────────────────────────────

def add_record(collection: str, model: BaseRecord) -> str:
    rid, doc, meta = _model_to_doc(model)
    _col(collection).add(ids=[rid], documents=[doc], metadatas=[meta])
    log.debug("add_record %s/%s", collection, rid)
    return rid


def get_record(collection: str, record_id: str) -> Optional[BaseRecord]:
    res = _col(collection).get(ids=[record_id])
    docs = res.get("documents") or []
    if not docs:
        return None
    return _doc_to_model(COLLECTIONS[collection], docs[0])


def get_records(
    collection: str,
    where: Optional[dict] = None,
    limit: Optional[int] = None,
) -> list[BaseRecord]:
    kwargs: dict[str, Any] = {}
    if where:
        kwargs["where"] = where
    if limit:
        kwargs["limit"] = limit
    res = _col(collection).get(**kwargs)
    docs = res.get("documents") or []
    return [_doc_to_model(COLLECTIONS[collection], d) for d in docs]


def update_record(collection: str, record_id: str, **fields) -> Optional[BaseRecord]:
    current = get_record(collection, record_id)
    if current is None:
        log.warning("update_record: missing %s/%s", collection, record_id)
        return None
    data = current.model_dump()
    data.update(fields)
    data["updated_at"] = datetime.utcnow()
    new_model = COLLECTIONS[collection].model_validate(data)
    rid, doc, meta = _model_to_doc(new_model)
    _col(collection).update(ids=[rid], documents=[doc], metadatas=[meta])
    log.debug("update_record %s/%s", collection, rid)
    return new_model


def delete_record(collection: str, record_id: str) -> bool:
    if get_record(collection, record_id) is None:
        return False
    _col(collection).delete(ids=[record_id])
    log.debug("delete_record %s/%s", collection, record_id)
    return True


def search_records(collection: str, query: str, n: int = 5) -> list[BaseRecord]:
    """Semantic search (uses Chroma's default embedding)."""
    res = _col(collection).query(query_texts=[query], n_results=n)
    docs = (res.get("documents") or [[]])[0]
    return [_doc_to_model(COLLECTIONS[collection], d) for d in docs]


def count_records(collection: str) -> int:
    return _col(collection).count()


# ─────────────────────────────────────────────────────────
# Dashboard metrics
# ─────────────────────────────────────────────────────────

def get_dashboard_metrics() -> dict:
    invoices = get_records("invoices")
    total_revenue = round(sum(i.total_inr for i in invoices), 2)
    paid_revenue = round(sum(i.paid_inr for i in invoices), 2)
    appointments = get_records("appointments")
    approved = sum(1 for a in appointments if a.status == AppointmentStatus.APPROVED)
    pending = sum(1 for a in appointments if a.status == AppointmentStatus.PENDING)
    inv_items = get_records("inventory")
    low_stock = sum(1 for i in inv_items if i.is_low_stock)
    return {
        "customers": count_records("customers"),
        "vehicles": count_records("vehicles"),
        "appointments_total": len(appointments),
        "appointments_pending": pending,
        "appointments_approved": approved,
        "inventory_items": len(inv_items),
        "low_stock_items": low_stock,
        "invoices_total_inr": total_revenue,
        "revenue_collected_inr": paid_revenue,
        "work_orders_open": sum(
            1 for w in get_records("work_orders")
            if w.status in (WorkOrderStatus.OPEN, WorkOrderStatus.IN_PROGRESS)
        ),
    }


# ─────────────────────────────────────────────────────────
# Demo data
# ─────────────────────────────────────────────────────────

def seed_demo_data(force: bool = False) -> None:
    """Seed realistic demo data once. Skips if any demo customer exists.

    Dates are computed relative to today so demo records never go stale.
    """
    from datetime import date as _date, time as _time, timedelta as _td
    _today = _date.today()

    init_db()
    existing_demo = get_records("customers", where={"is_demo": True})
    if existing_demo and not force:
        log.info("Demo data already present (%d customers). Skipping.", len(existing_demo))
        return
    if force:
        for coll in COLLECTIONS:
            for rec in get_records(coll):
                delete_record(coll, rec.id)
        log.info("Force reseed: cleared all collections.")

    # ── Services ─────────────────────────────────────
    services = [
        Service(name="General Servicing", description="Oil, filters, fluids, 20-point check",
                price_inr=2499, duration_minutes=120, is_demo=True),
        Service(name="Oil Change", description="Engine oil + oil filter replacement",
                price_inr=1499, duration_minutes=45, is_demo=True),
        Service(name="Brake Pad Replacement", description="Front or rear brake pads",
                price_inr=2999, duration_minutes=90, is_demo=True),
        Service(name="AC Service", description="AC gas top-up and cleaning",
                price_inr=3499, duration_minutes=150, is_demo=True),
        Service(name="Wheel Alignment", description="Four-wheel computerised alignment",
                price_inr=999, duration_minutes=60, is_demo=True),
        Service(name="Battery Replacement", description="Battery check + replacement",
                price_inr=5999, duration_minutes=30, is_demo=True),
    ]
    for s in services:
        add_record("services", s)
    svc_by_name = {s.name: s for s in services}

    # ── Customers + Vehicles ─────────────────────────
    customers = [
        Customer(name="Ravi Kumar", phone="+919876543210", email="ravi@example.com",
                 telegram_id=100000001, is_demo=True),
        Customer(name="Priya Sharma", phone="+919876543211", email="priya@example.com",
                 telegram_id=100000002, is_demo=True),
        Customer(name="Arjun Patel", phone="+919876543212", email="arjun@example.com",
                 is_demo=True),
    ]
    for c in customers:
        add_record("customers", c)

    vehicles = [
        Vehicle(customer_id=customers[0].id, make="Maruti", model="Swift",
                year=2019, registration="KA01AB1234", mileage_km=42000, is_demo=True),
        Vehicle(customer_id=customers[1].id, make="Hyundai", model="i20",
                year=2021, registration="KA02CD5678", mileage_km=21000, is_demo=True),
        Vehicle(customer_id=customers[2].id, make="Tata", model="Nexon",
                year=2022, registration="KA03EF9012", mileage_km=15000, is_demo=True),
    ]
    for v in vehicles:
        add_record("vehicles", v)

    # ── Mechanics ────────────────────────────────────
    mechanics = [
        Mechanic(name="Suresh", specialization="Engine & Transmission",
                 phone="+919900000001", is_demo=True),
        Mechanic(name="Mahesh", specialization="Brakes & Suspension",
                 phone="+919900000002", is_demo=True),
    ]
    for m in mechanics:
        add_record("mechanics", m)

    # ── Inventory ────────────────────────────────────
    inventory = [
        InventoryItem(part_name="Engine Oil 5W-30 (4L)", part_number="OIL-5W30",
                      quantity=12, unit_price_inr=1200, reorder_level=4, is_demo=True),
        InventoryItem(part_name="Oil Filter - Swift", part_number="OF-SWIFT",
                      quantity=2, unit_price_inr=350, reorder_level=5, is_demo=True),
        InventoryItem(part_name="Brake Pad - Front", part_number="BP-FRONT",
                      quantity=8, unit_price_inr=1800, reorder_level=3, is_demo=True),
        InventoryItem(part_name="Air Filter - i20", part_number="AF-I20",
                      quantity=1, unit_price_inr=450, reorder_level=3, is_demo=True),
        InventoryItem(part_name="Battery 12V 65Ah", part_number="BAT-65",
                      quantity=4, unit_price_inr=5200, reorder_level=2, is_demo=True),
    ]
    for i in inventory:
        add_record("inventory", i)

    # ── One completed appointment + work order + invoice (30 days ago) ──
    appt = Appointment(
        customer_id=customers[0].id, vehicle_id=vehicles[0].id,
        service_ids=[svc_by_name["General Servicing"].id],
        preferred_date=_today - _td(days=30), preferred_time=_time(10, 0),
        status=AppointmentStatus.COMPLETED, is_demo=True,
    )
    add_record("appointments", appt)
    wo = WorkOrder(appointment_id=appt.id, vehicle_id=vehicles[0].id,
                   mechanic_id=mechanics[0].id, status=WorkOrderStatus.COMPLETED,
                   progress_notes=["Servicing completed"], is_demo=True)
    add_record("work_orders", wo)
    inv = Invoice(appointment_id=appt.id,
                  line_items=[{"desc": "General Servicing", "qty": 1, "unit_price": 2499}],
                  total_inr=2499, paid_inr=2499, is_demo=True)
    add_record("invoices", inv)

    # ── One pending appointment (7 days from now, for owner approval demo) ──
    pending = Appointment(
        customer_id=customers[1].id, vehicle_id=vehicles[1].id,
        service_ids=[svc_by_name["AC Service"].id],
        preferred_date=_today + _td(days=7), preferred_time=_time(14, 30),
        status=AppointmentStatus.PENDING, is_demo=True,
    )
    add_record("appointments", pending)

    log.info("Demo data seeded successfully.")



        # ── Garage info (single record for FAQ answers) ──
    from schemas import BaseRecord as _BR  # noqa
    info = {
        "id": "garage_info",
        "name": "Shree Auto Works",
        "address": "Plot 42, Industrial Layout, Bengaluru 560058",
        "phone": "+918041234567",
        "hours_weekdays": "09:00–18:00",
        "hours_saturday": "09:00–14:00",
        "hours_sunday": "Closed",
        "policies": (
            "Appointments are confirmed only after owner approval. "
            "Payment is due at pickup. Warranty on parts is as per manufacturer."
        ),
        "is_demo": True,
    }
    from db import add_record as _add  # self-reference is fine at runtime
    _col("customer_conversations").upsert(
        ids=["garage_info"],
        documents=[json.dumps(info)],
        metadatas=[{"is_demo": True, "type": "garage_info"}],
    )
    log.info("Garage info seeded.")

if __name__ == "__main__":
    from logging_config import setup_logging
    setup_logging()
    init_db()
    seed_demo_data()
    print("\n✅ Database initialised at", settings.chroma_dir)
    print("Metrics:", json.dumps(get_dashboard_metrics(), indent=2))


    