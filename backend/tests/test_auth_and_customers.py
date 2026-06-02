from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from app.api.deps.auth import get_current_user
from app.api.routes import auth as auth_routes
from app.db.deps import get_db
from app.main import app
from app.models.crm import Customer
from fastapi.testclient import TestClient


class FakeUser:
    user_id = uuid.uuid4()
    email = "operator@isp.local"
    full_name = "Operator"
    is_active = True


class FakeScalarRows:
    def __init__(self, items):
        self._items = items

    def all(self):
        return list(self._items)


class FakeResult:
    def __init__(self, *, scalar=None, items=None):
        self._scalar = scalar
        self._items = items or []

    def scalar_one(self):
        return self._scalar

    def scalars(self):
        return FakeScalarRows(self._items)


class FakeCustomerSession:
    def __init__(self):
        self.customers: list[Customer] = []

    def add(self, obj):
        if isinstance(obj, Customer):
            self.customers.append(obj)

    def commit(self):
        return None

    def refresh(self, obj):
        now = datetime.now(timezone.utc)
        obj.customer_id = getattr(obj, "customer_id", None) or uuid.uuid4()
        obj.created_at = getattr(obj, "created_at", None) or now
        obj.updated_at = getattr(obj, "updated_at", None) or now
        obj.deleted_at = getattr(obj, "deleted_at", None)

    def execute(self, statement, params=None):
        text = str(statement).lower()
        active_customers = [c for c in self.customers if c.deleted_at is None]
        if "count" in text:
            return FakeResult(scalar=len(active_customers))
        return FakeResult(items=active_customers)

    def close(self):
        return None


@pytest.fixture(autouse=True)
def clean_app_overrides():
    app.dependency_overrides.clear()
    auth_routes._LOGIN_ATTEMPTS.clear()
    yield
    app.dependency_overrides.clear()
    auth_routes._LOGIN_ATTEMPTS.clear()


def test_auth_login_returns_token_pair(monkeypatch):
    def fake_login(db, *, email, password, user_agent, ip):
        assert email == "operator@isp.local"
        assert password == "operator"
        assert user_agent
        assert ip
        return "access-token", "refresh-token"

    monkeypatch.setattr(auth_routes.auth_service, "login", fake_login)

    def fake_db():
        yield object()

    app.dependency_overrides[get_db] = fake_db

    client = TestClient(app)
    response = client.post(
        "/api/auth/login",
        json={"email": "operator@isp.local", "password": "operator"},
        headers={"user-agent": "pytest"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "token_type": "bearer",
    }


def test_customers_create_then_list():
    session = FakeCustomerSession()

    def fake_db():
        yield session

    app.dependency_overrides[get_db] = fake_db
    app.dependency_overrides[get_current_user] = lambda: (FakeUser(), ["operator"])

    client = TestClient(app)
    create_response = client.post(
        "/api/customers",
        json={
            "customer_type": "individual",
            "full_name": "Test Customer",
            "phone": "+7-900-100-20-30",
        },
        headers={"Authorization": "Bearer test-token"},
    )

    assert create_response.status_code == 201
    customer = create_response.json()
    assert customer["full_name"] == "Test Customer"
    assert customer["customer_type"] == "individual"

    list_response = client.get(
        "/api/customers?limit=50",
        headers={"Authorization": "Bearer test-token"},
    )

    assert list_response.status_code == 200
    payload = list_response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["customer_id"] == customer["customer_id"]
