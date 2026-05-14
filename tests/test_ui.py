from __future__ import annotations


def test_ui_login_get(client):
    r = client.get("/ui/login")
    assert r.status_code == 200
    assert "Вход" in r.text


def test_ui_login_bad_password(client, admin_headers):
    r = client.post(
        "/ui/login",
        data={"email": "admin@example.com", "password": "wrongpassword"},
    )
    assert r.status_code == 401


def test_ui_login_ok_and_panel(client):
    client.post(
        "/auth/register",
        json={
            "email": "admin@example.com",
            "password": "adminpass1",
            "full_name": "Admin User",
            "role": "admin",
        },
    )
    r = client.post("/ui/login", data={"email": "admin@example.com", "password": "adminpass1"}, follow_redirects=False)
    assert r.status_code == 303
    assert "access_token" in r.cookies
    panel = client.get("/ui/panel", cookies=r.cookies)
    assert panel.status_code == 200
    assert "Restaurant OS" in panel.text


def test_ui_admin_staff_requires_admin(client, admin_headers):
    r = client.post("/ui/login", data={"email": "admin@example.com", "password": "adminpass1"}, follow_redirects=False)
    admin_cookie = r.cookies
    staff = client.get("/ui/admin/staff", cookies=admin_cookie)
    assert staff.status_code == 200

    client.post(
        "/staff",
        headers=admin_headers,
        json={
            "email": "waiteronly@example.com",
            "password": "waiterpass1",
            "full_name": "Waiter",
            "role": "waiter",
        },
    )
    rw = client.post(
        "/auth/login",
        json={"email": "waiteronly@example.com", "password": "waiterpass1"},
    )
    wc = {"access_token": rw.json()["access_token"]}
    client.cookies.clear()
    bad = client.get("/ui/admin/staff", cookies=wc)
    assert bad.status_code == 403


def test_ui_root_redirect(client):
    r = client.get("/ui/", follow_redirects=False)
    assert r.status_code == 302
    assert "/ui/login" in r.headers["location"]


def test_auth_me_with_cookie(client):
    client.post(
        "/auth/register",
        json={
            "email": "admin@example.com",
            "password": "adminpass1",
            "full_name": "Admin User",
            "role": "admin",
        },
    )
    r = client.post("/ui/login", data={"email": "admin@example.com", "password": "adminpass1"}, follow_redirects=False)
    me = client.get("/auth/me", cookies=r.cookies)
    assert me.status_code == 200
    assert me.json()["email"] == "admin@example.com"
