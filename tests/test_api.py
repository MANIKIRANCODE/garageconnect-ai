"""Tests for FastAPI endpoints."""
import pytest
from fastapi.testclient import TestClient

from main import app
from config import settings


client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_unauthenticated_customers_rejected():
    r = client.get("/api/customers")
    assert r.status_code == 401


def test_login_wrong_password():
    if not settings.owner_password_hash:
        pytest.skip("OWNER_PASSWORD_HASH not set")
    r = client.post("/api/auth/login",
                    data={"username": "owner", "password": "wrong"})
    assert r.status_code == 401


def test_login_and_access_customers():
    import os
    pwd = os.environ.get("TEST_OWNER_PASSWORD")
    if not pwd:
        pytest.skip("TEST_OWNER_PASSWORD not set")
    if not settings.owner_password_hash:
        pytest.skip("OWNER_PASSWORD_HASH not set")
    r = client.post("/api/auth/login",
                    data={"username": "owner", "password": pwd})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r2 = client.get("/api/customers", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 200
    assert isinstance(r2.json(), list)