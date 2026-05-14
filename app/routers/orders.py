from __future__ import annotations

import datetime as dt
from datetime import timezone
from decimal import Decimal

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select
from sqlalchemy.orm import Session, selectinload

from app.billing import compute_bill
from app.database import get_db
from app.deps import get_current_user, require_roles
from app.models import MenuItem, Order, OrderLine, RestaurantTable, User
from app.schemas import (
    OrderCreate,
    OrderLineCreate,
    OrderLineKitchenUpdate,
    OrderLineRead,
    OrderRead,
    OrderUpdate,
    PayOrderResponse,
)

router = APIRouter(prefix="/orders", tags=["orders"])

_OPEN_STATUSES = ("open", "sent_to_kitchen", "in_progress", "ready", "served")


def _order_to_read(o: Order) -> OrderRead:
    return OrderRead(
        id=o.id,
        table_id=o.table_id,
        waiter_id=o.waiter_id,
        status=o.status,
        notes=o.notes,
        subtotal=o.subtotal,
        service_fee=o.service_fee,
        total=o.total,
        created_at=o.created_at,
        paid_at=o.paid_at,
        lines=[OrderLineRead.model_validate(ln) for ln in o.lines],
    )


@router.get("", response_model=list[OrderRead])
def list_orders(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> list[OrderRead]:
    q = select(Order).options(selectinload(Order.lines)).order_by(Order.id.desc())
    if status_filter:
        q = q.where(Order.status == status_filter)
    if user.role == "waiter":
        q = q.where(Order.waiter_id == user.id)
    rows = db.scalars(q.offset(skip).limit(limit)).all()
    return [_order_to_read(o) for o in rows]


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "manager", "waiter")),
) -> OrderRead:
    table = db.get(RestaurantTable, payload.table_id)
    if table is None or not table.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Стол не найден или отключён")
    conflict = db.scalar(
        select(Order).where(
            and_(
                Order.table_id == payload.table_id,
                Order.status.in_(_OPEN_STATUSES),
            )
        )
    )
    if conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="На этом столе уже есть открытый заказ")
    o = Order(table_id=payload.table_id, waiter_id=user.id, status="open", notes=payload.notes)
    db.add(o)
    db.commit()
    db.refresh(o)
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == o.id)).unique().one()
    return _order_to_read(o)


@router.get("/kitchen-queue", response_model=list[OrderRead])
def kitchen_queue(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "manager", "kitchen")),
) -> list[OrderRead]:
    q = (
        select(Order)
        .options(selectinload(Order.lines))
        .where(
            and_(
                Order.status.in_(("sent_to_kitchen", "in_progress", "ready")),
                Order.id.in_(
                    select(OrderLine.order_id).where(
                        OrderLine.kitchen_status.in_(("queued", "cooking", "ready", "pending"))
                    )
                ),
            )
        )
        .order_by(Order.id)
    )
    rows = db.scalars(q).unique().all()
    return [_order_to_read(o) for o in rows]


@router.get("/{order_id}", response_model=OrderRead)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> OrderRead:
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == order_id)).unique().one_or_none()
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Заказ не найден")
    if user.role == "waiter" and o.waiter_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Нет доступа к этому заказу")
    return _order_to_read(o)


@router.put("/{order_id}", response_model=OrderRead)
def update_order(
    order_id: int,
    payload: OrderUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "manager", "waiter")),
) -> OrderRead:
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == order_id)).unique().one_or_none()
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Заказ не найден")
    if user.role == "waiter" and o.waiter_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Нет доступа к этому заказу")
    data = payload.model_dump(exclude_unset=True)
    if "status" in data:
        if o.status == "paid":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Оплаченный заказ нельзя менять")
        o.status = data["status"]
    if "notes" in data:
        o.notes = data["notes"]
    db.commit()
    db.refresh(o)
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == order_id)).unique().one()
    return _order_to_read(o)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    o = db.get(Order, order_id)
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Заказ не найден")
    if user.role not in ("admin", "manager") and (user.role != "waiter" or o.waiter_id != user.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Нет прав на удаление")
    if o.status not in ("open", "cancelled") and user.role != "admin":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Удалить можно только черновик/отменённый заказ")
    if o.status == "open" and o.lines and user.role != "admin":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Сначала удалите позиции или отмените заказ")
    db.delete(o)
    db.commit()


@router.post("/{order_id}/lines", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def add_order_line(
    order_id: int,
    payload: OrderLineCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "manager", "waiter")),
) -> OrderRead:
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == order_id)).unique().one_or_none()
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Заказ не найден")
    if user.role == "waiter" and o.waiter_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Нет доступа")
    if o.status not in ("open",):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="В заказ нельзя добавлять позиции в текущем статусе")
    item = db.get(MenuItem, payload.menu_item_id)
    if item is None or not item.is_available:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Блюдо недоступно")
    ln = OrderLine(
        order_id=o.id,
        menu_item_id=item.id,
        quantity=payload.quantity,
        unit_price=item.price,
        kitchen_status="pending",
    )
    db.add(ln)
    db.commit()
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == order_id)).unique().one()
    return _order_to_read(o)


@router.patch("/{order_id}/lines/{line_id}", response_model=OrderRead)
def patch_line_kitchen(
    order_id: int,
    line_id: int,
    payload: OrderLineKitchenUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "manager", "kitchen")),
) -> OrderRead:
    ln = db.get(OrderLine, line_id)
    if ln is None or ln.order_id != order_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Строка заказа не найдена")
    ln.kitchen_status = payload.kitchen_status
    o = db.get(Order, order_id)
    if o and o.status == "open":
        o.status = "sent_to_kitchen"
    db.commit()
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == order_id)).unique().one()
    return _order_to_read(o)


def _lines_subtotal(lines: list[OrderLine]) -> Decimal:
    total = Decimal("0")
    for ln in lines:
        total += Decimal(ln.unit_price) * ln.quantity
    return total


@router.post("/{order_id}/pay", response_model=PayOrderResponse)
def pay_order(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "manager", "waiter")),
) -> PayOrderResponse:
    o = db.scalars(select(Order).options(selectinload(Order.lines)).where(Order.id == order_id)).unique().one_or_none()
    if o is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Заказ не найден")
    if user.role == "waiter" and o.waiter_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Нет доступа")
    if o.status in ("paid", "cancelled"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Заказ уже закрыт")
    if not o.lines:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Нельзя оплатить пустой заказ")
    table = db.get(RestaurantTable, o.table_id)
    if table is None:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Стол не найден")
    subtotal = _lines_subtotal(list(o.lines))
    bill = compute_bill(subtotal, table.seats)
    o.subtotal = bill.subtotal
    o.service_fee = bill.service_fee
    o.total = bill.total
    o.status = "paid"
    o.paid_at = dt.datetime.now(timezone.utc)
    db.commit()
    return PayOrderResponse(
        order_id=o.id,
        status=o.status,
        subtotal=bill.subtotal,
        service_fee=bill.service_fee,
        total=bill.total,
    )
