from __future__ import annotations

from decimal import Decimal


def test_bad_code_lab3_matches_refactored_billing():
    from app.bad_code_lab3 import ugly_bill
    from app.billing import compute_bill

    for seats in (2, 4, 8):
        sub = Decimal("100.00")
        u = ugly_bill(sub, seats)
        c = compute_bill(sub, seats)
        assert u[0] == c.subtotal and u[1] == c.service_fee and u[2] == c.total


def test_menu_get_put_delete(client, admin_headers):
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00777",
            "name": "Tea",
            "price": "50.00",
            "category": "drinks",
            "is_available": True,
            "prep_time_minutes": 3,
        },
    )
    mid = m.json()["id"]
    g = client.get(f"/menu/{mid}", headers=admin_headers)
    assert g.status_code == 200
    u = client.put(f"/menu/{mid}", headers=admin_headers, json={"name": "Green Tea"})
    assert u.status_code == 200
    d = client.delete(f"/menu/{mid}", headers=admin_headers)
    assert d.status_code == 204


def test_tables_get_put_delete(client, admin_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "TB-001", "seats": 4, "zone": "terrace", "is_active": True},
    )
    tid = t.json()["id"]
    assert client.get(f"/tables/{tid}", headers=admin_headers).status_code == 200
    assert client.put(f"/tables/{tid}", headers=admin_headers, json={"seats": 6}).status_code == 200
    assert client.delete(f"/tables/{tid}", headers=admin_headers).status_code == 204


def test_staff_list_and_patch(client, admin_headers):
    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "mgr@example.com",
            "password": "mgrpass123",
            "full_name": "Manager",
            "role": "manager",
        },
    )
    lst = client.get("/staff", headers=admin_headers)
    assert lst.status_code == 200
    uid = next(u["id"] for u in lst.json() if u["email"] == "mgr@example.com")
    p = client.patch(f"/staff/{uid}", headers=admin_headers, json={"full_name": "Lead Manager"})
    assert p.status_code == 200


def test_order_404_and_delete_open(client, admin_headers, waiter_headers):
    assert client.get("/orders/99999", headers=waiter_headers).status_code == 404
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "DL-001", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    assert client.delete(f"/orders/{oid}", headers=waiter_headers).status_code == 204


def test_order_update_status(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "ST-099", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    u = client.put(f"/orders/{oid}", headers=waiter_headers, json={"status": "cancelled"})
    assert u.status_code == 200
    assert u.json()["status"] == "cancelled"


def test_analytics_health_sql(client, admin_headers):
    r = client.get("/analytics/health-sql", headers=admin_headers)
    assert r.status_code == 200


def test_menu_list_category_filter(client, admin_headers):
    client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00666",
            "name": "Coffee",
            "price": "80.00",
            "category": "drinks",
            "is_available": True,
            "prep_time_minutes": 2,
        },
    )
    r = client.get("/menu?category=drinks", headers=admin_headers)
    assert r.status_code == 200
    assert all(row["category"] == "drinks" for row in r.json())


def test_auth_me(client, admin_headers):
    r = client.get("/auth/me", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["role"] == "admin"


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_second_user_forbidden(client, admin_headers):
    r = client.post(
        "/auth/register",
        json={
            "email": "other@example.com",
            "password": "longpassword1",
            "full_name": "Other Admin",
            "role": "admin",
        },
    )
    assert r.status_code == 403


def test_login_invalid(client):
    r = client.post("/auth/login", json={"email": "nope@example.com", "password": "wrong"})
    assert r.status_code == 401


def test_orders_crud_and_pay(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "MN-001", "seats": 6, "zone": "main", "is_active": True},
    )
    assert t.status_code == 201
    table_id = t.json()["id"]

    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00100",
            "name": "Soup",
            "description": None,
            "price": "150.00",
            "category": "starters",
            "is_available": True,
            "prep_time_minutes": 10,
        },
    )
    assert m.status_code == 201, m.text
    menu_id = m.json()["id"]

    o = client.post("/orders", headers=waiter_headers, json={"table_id": table_id, "notes": "no onion"})
    assert o.status_code == 201, o.text
    order_id = o.json()["id"]

    r = client.post(
        f"/orders/{order_id}/lines",
        headers=waiter_headers,
        json={"menu_item_id": menu_id, "quantity": 2},
    )
    assert r.status_code == 201, r.text

    pay = client.post(f"/orders/{order_id}/pay", headers=waiter_headers)
    assert pay.status_code == 200, pay.text
    body = pay.json()
    assert body["status"] == "paid"
    assert Decimal(body["subtotal"]) == Decimal("300.00")
    assert Decimal(body["service_fee"]) == Decimal("21.00")
    assert Decimal(body["total"]) == Decimal("321.00")


def test_duplicate_open_order_on_table(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "VIP-001", "seats": 2, "zone": "vip", "is_active": True},
    )
    tid = t.json()["id"]
    assert client.post("/orders", headers=waiter_headers, json={"table_id": tid}).status_code == 201
    r = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    assert r.status_code == 409


def test_waiter_cannot_see_other_waiter_order(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "VIP-002", "seats": 2, "zone": "vip", "is_active": True},
    )
    tid = t.json()["id"]
    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "waiter2@example.com",
            "password": "waiterpass2",
            "full_name": "Waiter Two",
            "role": "waiter",
        },
    )
    r = client.post("/auth/login", json={"email": "waiter2@example.com", "password": "waiterpass2"})
    w2 = {"Authorization": f"Bearer {r.json()['access_token']}"}

    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]

    r2 = client.get(f"/orders/{oid}", headers=w2)
    assert r2.status_code == 403


def test_billing_edges():
    from app.billing import compute_bill

    b = compute_bill(Decimal("100"), 2)
    assert b.service_fee == Decimal("0")

    b2 = compute_bill(Decimal("100"), 4)
    assert b2.service_fee == Decimal("7.00")

    b3 = compute_bill(Decimal("100"), 8)
    assert b3.service_fee == Decimal("12.00")


def test_billing_invalid():
    from app.billing import compute_bill

    import pytest

    with pytest.raises(ValueError):
        compute_bill(Decimal("-1"), 4)
    with pytest.raises(ValueError):
        compute_bill(Decimal("10"), 0)


def test_table_code_validation(client, admin_headers):
    bad = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "bad", "seats": 2, "zone": "z", "is_active": True},
    )
    assert bad.status_code == 422


def test_menu_sku_validation(client, admin_headers):
    bad = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "WRONG",
            "name": "X",
            "price": "1",
            "category": "c",
            "is_available": True,
            "prep_time_minutes": 5,
        },
    )
    assert bad.status_code == 422


def test_kitchen_queue_and_line_patch(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "KT-001", "seats": 2, "zone": "kitchen", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00999",
            "name": "Steak",
            "price": "500.00",
            "category": "mains",
            "is_available": True,
            "prep_time_minutes": 20,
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
            "email": "chef@example.com",
            "password": "chefpass12",
            "full_name": "Chef",
            "role": "kitchen",
        },
    )
    r = client.post("/auth/login", json={"email": "chef@example.com", "password": "chefpass12"})
    kitchen_h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    ln_id = client.get(f"/orders/{oid}", headers=waiter_headers).json()["lines"][0]["id"]
    p = client.patch(
        f"/orders/{oid}/lines/{ln_id}",
        headers=kitchen_h,
        json={"kitchen_status": "cooking"},
    )
    assert p.status_code == 200
    q = client.get("/orders/kitchen-queue", headers=kitchen_h)
    assert q.status_code == 200


def test_analytics_top_menu(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "TP-001", "seats": 2, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00888",
            "name": "Pasta",
            "price": "200.00",
            "category": "mains",
            "is_available": True,
            "prep_time_minutes": 12,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 3})
    client.post(f"/orders/{oid}/pay", headers=waiter_headers)
    top = client.get("/analytics/top-menu-items", headers=admin_headers)
    assert top.status_code == 200
    data = top.json()
    assert isinstance(data, list)
    assert any(row["sku"] == "RST00888" for row in data)


def test_analytics_summary(client, admin_headers, waiter_headers):
    t = client.post(
        "/tables",
        headers=admin_headers,
        json={"code": "MN-010", "seats": 4, "zone": "main", "is_active": True},
    )
    tid = t.json()["id"]
    m = client.post(
        "/menu",
        headers=admin_headers,
        json={
            "sku": "RST00101",
            "name": "Salad",
            "price": "90.00",
            "category": "salad",
            "is_available": True,
            "prep_time_minutes": 5,
        },
    )
    mid = m.json()["id"]
    o = client.post("/orders", headers=waiter_headers, json={"table_id": tid})
    oid = o.json()["id"]
    client.post(f"/orders/{oid}/lines", headers=waiter_headers, json={"menu_item_id": mid, "quantity": 1})
    client.post(f"/orders/{oid}/pay", headers=waiter_headers)

    s = client.get("/analytics/summary", headers=admin_headers)
    assert s.status_code == 200
    assert s.json()["orders_today"] >= 1
