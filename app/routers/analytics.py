from __future__ import annotations

from datetime import datetime, timedelta, timezone

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import MenuItem, Order, OrderLine
from app.schemas import SummaryReport, TopMenuRow

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=SummaryReport)
def summary(
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin", "manager")),
) -> SummaryReport:
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    orders_today = db.scalar(select(func.count()).select_from(Order).where(Order.created_at >= start)) or 0
    revenue = db.scalar(
        select(func.coalesce(func.sum(Order.total), 0)).where(Order.paid_at.isnot(None), Order.paid_at >= start)
    )

    revenue_today = Decimal(str(revenue or 0))
    open_orders = db.scalar(
        select(func.count()).select_from(Order).where(Order.status.in_(("open", "sent_to_kitchen", "in_progress", "ready", "served")))
    ) or 0
    active_tables = db.scalar(
        select(func.count(func.distinct(Order.table_id))).where(Order.status.in_(("open", "sent_to_kitchen", "in_progress", "ready", "served")))
    ) or 0
    return SummaryReport(
        orders_today=int(orders_today),
        revenue_today=revenue_today,
        open_orders=int(open_orders),
        active_tables=int(active_tables),
    )


@router.get("/top-menu-items", response_model=list[TopMenuRow])
def top_menu_items(
    db: Session = Depends(get_db),
    days: int = 30,
    limit: int = 10,
    _: object = Depends(require_roles("admin", "manager")),
) -> list[TopMenuRow]:
    """
    Задание 9 (SQL): топ блюд по выручке за период — реализовано через SQLAlchemy Core.
    Сырой SQL см. файл sql/top_menu_revenue.sql в репозитории.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    stmt = (
        select(
            MenuItem.id.label("menu_item_id"),
            MenuItem.name,
            MenuItem.sku,
            func.coalesce(func.sum(OrderLine.quantity), 0).label("units_sold"),
            func.coalesce(func.sum(OrderLine.quantity * OrderLine.unit_price), 0).label("revenue"),
        )
        .join(OrderLine, OrderLine.menu_item_id == MenuItem.id)
        .join(Order, Order.id == OrderLine.order_id)
        .where(Order.paid_at.isnot(None), Order.paid_at >= since)
        .group_by(MenuItem.id, MenuItem.name, MenuItem.sku)
        .order_by(func.sum(OrderLine.quantity * OrderLine.unit_price).desc())
        .limit(limit)
    )
    rows = db.execute(stmt).all()
    return [
        TopMenuRow(
            menu_item_id=r.menu_item_id,
            name=r.name,
            sku=r.sku,
            units_sold=int(r.units_sold or 0),
            revenue=r.revenue,
        )
        for r in rows
    ]


@router.get("/health-sql")
def health_raw_sql(db: Session = Depends(get_db)) -> dict[str, str]:
    """Проверка подключения к БД без ORM (диагностика)."""
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
