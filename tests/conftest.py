# conftest: переменные окружения до импорта приложения
from __future__ import annotations

import os
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parent
_test_db = _ROOT / "_pytest_restaurant.sqlite"
if _test_db.exists():
    _test_db.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_test_db}"
os.environ["JWT_SECRET"] = "unit-test-secret-key-32chars-minimum-x"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_database() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    r = client.post(
        "/auth/register",
        json={
            "email": "admin@example.com",
            "password": "adminpass1",
            "full_name": "Admin User",
            "role": "admin",
        },
    )
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"email": "admin@example.com", "password": "adminpass1"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def waiter_headers(client: TestClient, admin_headers: dict[str, str]) -> dict[str, str]:
    r = client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "waiter@example.com",
            "password": "waiterpass1",
            "full_name": "Waiter One",
            "role": "waiter",
        },
    )
    assert r.status_code == 201, r.text
    r = client.post("/auth/login", json={"email": "waiter@example.com", "password": "waiterpass1"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
