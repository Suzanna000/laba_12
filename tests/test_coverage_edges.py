from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import TableCreate


def test_register_first_user_must_be_admin(client):
    r = client.post(
        "/auth/register",
        json={
            "email": "mgronly@example.com",
            "password": "longpassword1",
                "full_name": "XX",
            "role": "manager",
        },
    )
    assert r.status_code == 400


def test_login_inactive_user(client, admin_headers):
    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "gone@example.com",
            "password": "longpassword1",
            "full_name": "Inactive",
            "role": "waiter",
        },
    )
    lst = client.get("/staff", headers=admin_headers)
    uid = next(u["id"] for u in lst.json() if u["email"] == "gone@example.com")
    client.patch(f"/staff/{uid}", headers=admin_headers, json={"is_active": False})
    r = client.post("/auth/login", json={"email": "gone@example.com", "password": "longpassword1"})
    assert r.status_code == 403


def test_auth_me_invalid_bearer(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer not-a-valid-jwt"})
    assert r.status_code == 401


def test_auth_me_missing_auth(client):
    assert client.get("/auth/me").status_code == 401


def test_table_code_schema_validator():
    with pytest.raises(ValidationError):
        TableCreate(code="xx-001", seats=2, zone="z", is_active=True)


def test_menu_duplicate_sku(client, admin_headers):
    client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00001",
            "name": "A",
            "price": "10.00",
            "category": "c",
            "is_available": True,
            "prep_time_minutes": 5,
        },
    )
    r = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00001",
            "name": "B",
            "price": "11.00",
            "category": "c",
            "is_available": True,
            "prep_time_minutes": 5,
        },
    )
    assert r.status_code == 409


def test_table_duplicate_code(client, admin_headers):
    client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "AB-001", "seats": 2, "zone": "z", "is_active": True},
    )
    r = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "AB-001", "seats": 3, "zone": "z", "is_active": True},
    )
    assert r.status_code == 409


def test_table_menu_get_404(client, admin_headers):
    assert client.get("/tables/99999", headers=admin_headers).status_code == 404
    assert client.get("/menu/99999", headers=admin_headers).status_code == 404


def test_staff_patch_404(client, admin_headers):
    assert client.patch("/staff/99999", headers=admin_headers, json={"full_name": "Nope"}).status_code == 404


def test_staff_duplicate_email(client, admin_headers):
    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "dup@example.com",
            "password": "longpassword1",
            "full_name": "One",
            "role": "waiter",
        },
    )
    r = client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "dup@example.com",
            "password": "longpassword1",
            "full_name": "Two",
            "role": "waiter",
        },
    )
    assert r.status_code == 409


def test_orders_list_status_filter_manager(client, admin_headers):
    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "mgr@example.com",
            "password": "mgrpassword1",
            "full_name": "Manager",
            "role": "manager",
        },
    )
    r = client.post("/auth/login", json={"email": "mgr@example.com", "password": "mgrpassword1"})
    mh = {"Authorization": f"Bearer {r.json()['access_token']}"}
    lst = client.get("/orders?status=paid", headers=mh)
    assert lst.status_code == 200


def test_pay_empty_order(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "PY-001", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    assert client.post(f"/orders/{oid}/pay", headers=waiter_headers).status_code == 400


def test_pay_twice(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "PY-002", "seats": 4, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00002",
            "name": "Snack",
            "price": "50.00",
            "category": "food",
            "is_available": True,
            "prep_time_minutes": 5,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 1})
    assert client.post(f"/orders/{oid}/pay", headers=waiter_headers).status_code == 200
    assert client.post(f"/orders/{oid}/pay", headers=waiter_headers).status_code == 400


def test_update_paid_order_forbidden(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "PY-003", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00003",
            "name": "Water",
            "price": "10.00",
            "category": "drinks",
            "is_available": True,
            "prep_time_minutes": 1,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 1})
    client.post(f"/orders/{oid}/pay", headers=waiter_headers)
    u = client.put(f"/orders/{oid}", headers=waiter_headers, json={"status": "open"})
    assert u.status_code == 400


def test_delete_order_with_lines_admin_ok(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "DL-900", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00900",
            "name": "X",
            "price": "1.00",
            "category": "c",
            "is_available": True,
            "prep_time_minutes": 1,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 1})
    assert client.delete(f"/orders/{oid}", headers=admin_headers).status_code == 204


def test_add_line_unavailable_item(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "NA-001", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00901",
            "name": "Off",
            "price": "1.00",
            "category": "c",
            "is_available": False,
            "prep_time_minutes": 1,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    r = client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 1})
    assert r.status_code == 400


def test_patch_kitchen_line_wrong_order(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "LN-001", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00902",
            "name": "Y",
            "price": "2.00",
            "category": "c",
            "is_available": True,
            "prep_time_minutes": 1,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 1})
    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "chef2@example.com",
            "password": "chefpass12",
            "full_name": "Chef2",
            "role": "kitchen",
        },
    )
    r = client.post("/auth/login", json={"email": "chef2@example.com", "password": "chefpass12"})
    kh = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.patch(f"/orders/{oid}/lines/99999", headers=kh, json={"kitchen_status": "cooking"}).status_code == 404


def test_pay_order_wrong_waiter(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "PW-001", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00903",
            "name": "Z",
            "price": "3.00",
            "category": "c",
            "is_available": True,
            "prep_time_minutes": 1,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 1})
    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "waiterb@example.com",
            "password": "waiterbpass1",
            "full_name": "Waiter B",
            "role": "waiter",
        },
    )
    r = client.post("/auth/login", json={"email": "waiterb@example.com", "password": "waiterbpass1"})
    wb = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.post(f"/orders/{oid}/pay", headers=wb).status_code == 403
