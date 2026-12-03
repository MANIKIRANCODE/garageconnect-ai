"""Tests for the ChromaDB persistence layer."""
import pytest
from db import (
    init_db, add_record, get_record, get_records, update_record,
    delete_record, count_records, get_dashboard_metrics, seed_demo_data,
)
from schemas import Customer


@pytest.fixture(scope="module", autouse=True)
def _init():
    init_db()
    seed_demo_data()


def test_collections_exist():
    assert count_records("customers") >= 3
    assert count_records("services") >= 6


def test_add_get_delete_roundtrip():
    c = Customer(name="Test User", phone="+911111111111", is_demo=True)
    rid = add_record("customers", c)
    fetched = get_record("customers", rid)
    assert fetched is not None
    assert fetched.name == "Test User"
    assert delete_record("customers", rid)
    assert get_record("customers", rid) is None


def test_update_record():
    c = Customer(name="Before", phone="+912222222222", is_demo=True)
    rid = add_record("customers", c)
    updated = update_record("customers", rid, name="After")
    assert updated.name == "After"
    delete_record("customers", rid)


def test_metrics_shape():
    m = get_dashboard_metrics()
    for key in ("customers", "invoices_total_inr", "appointments_pending"):
        assert key in m