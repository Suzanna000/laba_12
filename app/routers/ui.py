"""Минимальная веб-панель (Jinja2): логин по cookie JWT и сводка для админа/менеджера/официанта."""

from __future__ import annotations

from pathlib import Path
from typing import Union

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.models import Order, RestaurantTable, User
from app.security import create_access_token, verify_password

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

router = APIRouter(prefix="/ui", tags=["ui"])


@router.get("/", response_class=HTMLResponse)
def ui_root(request: Request) -> RedirectResponse:
    return RedirectResponse(url="/ui/login", status_code=status.HTTP_302_FOUND)


@router.get("/login", response_class=HTMLResponse)
def ui_login_get(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="ui_login.html", context={"error": None})


@router.post("/login", response_model=None)
def ui_login_post(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
) -> Union[RedirectResponse, HTMLResponse]:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request=request,
            name="ui_login.html",
            context={"error": "Неверный email или пароль"},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.is_active:
        return templates.TemplateResponse(
            request=request,
            name="ui_login.html",
            context={"error": "Аккаунт отключён"},
            status_code=status.HTTP_403_FORBIDDEN,
        )
    settings = get_settings()
    token = create_access_token(str(user.id), {"role": user.role})
    resp = RedirectResponse(url="/ui/panel", status_code=status.HTTP_303_SEE_OTHER)
    max_age = int(settings.access_token_expire_minutes * 60)
    resp.set_cookie(
        key="access_token",
        value=token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=False,
    )
    return resp


@router.get("/logout")
def ui_logout() -> RedirectResponse:
    resp = RedirectResponse(url="/ui/login", status_code=status.HTTP_303_SEE_OTHER)
    resp.delete_cookie("access_token")
    return resp


@router.get("/panel", response_class=HTMLResponse)
def ui_panel(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> HTMLResponse:
    tables_n = db.scalar(select(func.count()).select_from(RestaurantTable)) or 0
    orders_q = select(Order).order_by(Order.id.desc()).limit(15)
    if user.role == "waiter":
        orders_q = orders_q.where(Order.waiter_id == user.id)
    orders = db.scalars(orders_q).all()
    staff_preview: list[User] = []
    if user.role in ("admin", "manager"):
        staff_preview = list(db.scalars(select(User).order_by(User.id).limit(8)).all())
    return templates.TemplateResponse(
        request=request,
        name="ui_panel.html",
        context={
            "user": user,
            "tables_n": tables_n,
            "orders": orders,
            "staff_preview": staff_preview,
            "show_admin": user.role == "admin",
        },
    )


@router.get("/admin/staff", response_class=HTMLResponse)
def ui_admin_staff(
    request: Request,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
) -> HTMLResponse:
    rows = db.scalars(select(User).order_by(User.id).limit(100)).all()
    return templates.TemplateResponse(
        request=request,
        name="ui_staff.html",
        context={"users": rows},
    )
