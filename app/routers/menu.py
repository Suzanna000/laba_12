from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import MenuItem
from app.schemas import MenuItemCreate, MenuItemRead, MenuItemUpdate

router = APIRouter(prefix="/menu", tags=["menu"])


@router.get("", response_model=list[MenuItemRead])
def list_menu(
    db: Session = Depends(get_db),
    category: Optional[str] = Query(None, max_length=80),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    _: object = Depends(require_roles("admin", "manager", "waiter", "kitchen")),
) -> list[MenuItemRead]:
    q = select(MenuItem).order_by(MenuItem.category, MenuItem.name)
    if category:
        q = q.where(MenuItem.category == category)
    rows = db.scalars(q.offset(skip).limit(limit)).all()
    return [MenuItemRead.model_validate(r) for r in rows]


@router.post("", response_model=MenuItemRead, status_code=status.HTTP_201_CREATED)
def create_menu_item(
    payload: MenuItemCreate,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin", "manager")),
) -> MenuItemRead:
    if db.scalar(select(MenuItem).where(MenuItem.sku == payload.sku)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="SKU уже занят")
    m = MenuItem(
        sku=payload.sku,
        name=payload.name,
        description=payload.description,
        price=payload.price,
        category=payload.category,
        is_available=payload.is_available,
        prep_time_minutes=payload.prep_time_minutes,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return MenuItemRead.model_validate(m)


@router.get("/{item_id}", response_model=MenuItemRead)
def get_menu_item(
    item_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin", "manager", "waiter", "kitchen")),
) -> MenuItemRead:
    m = db.get(MenuItem, item_id)
    if m is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Позиция меню не найдена")
    return MenuItemRead.model_validate(m)


@router.put("/{item_id}", response_model=MenuItemRead)
def update_menu_item(
    item_id: int,
    payload: MenuItemUpdate,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin", "manager")),
) -> MenuItemRead:
    m = db.get(MenuItem, item_id)
    if m is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Позиция меню не найдена")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(m, k, v)
    db.commit()
    db.refresh(m)
    return MenuItemRead.model_validate(m)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu_item(
    item_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin")),
) -> None:
    m = db.get(MenuItem, item_id)
    if m is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Позиция меню не найдена")
    db.delete(m)
    db.commit()
