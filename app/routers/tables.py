from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import RestaurantTable
from app.schemas import TableCreate, TableRead, TableUpdate

router = APIRouter(prefix="/tables", tags=["tables"])


@router.get("", response_model=list[TableRead])
def list_tables(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    _: object = Depends(require_roles("admin", "manager", "waiter", "kitchen")),
) -> list[TableRead]:
    rows = db.scalars(select(RestaurantTable).order_by(RestaurantTable.id).offset(skip).limit(limit)).all()
    return [TableRead.model_validate(r) for r in rows]


@router.post("", response_model=TableRead, status_code=status.HTTP_201_CREATED)
def create_table(
    payload: TableCreate,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin", "manager")),
) -> TableRead:
    if db.scalar(select(RestaurantTable).where(RestaurantTable.code == payload.code)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Стол с таким кодом уже есть")
    t = RestaurantTable(code=payload.code, seats=payload.seats, zone=payload.zone, is_active=payload.is_active)
    db.add(t)
    db.commit()
    db.refresh(t)
    return TableRead.model_validate(t)


@router.get("/{table_id}", response_model=TableRead)
def get_table(
    table_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin", "manager", "waiter", "kitchen")),
) -> TableRead:
    t = db.get(RestaurantTable, table_id)
    if t is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Стол не найден")
    return TableRead.model_validate(t)


@router.put("/{table_id}", response_model=TableRead)
def update_table(
    table_id: int,
    payload: TableUpdate,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin", "manager")),
) -> TableRead:
    t = db.get(RestaurantTable, table_id)
    if t is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Стол не найден")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return TableRead.model_validate(t)


@router.delete("/{table_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_table(
    table_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("admin")),
) -> None:
    t = db.get(RestaurantTable, table_id)
    if t is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Стол не найден")
    db.delete(t)
    db.commit()
