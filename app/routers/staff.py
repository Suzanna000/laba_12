from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import User
from app.schemas import UserAdminUpdate, UserCreate, UserRead
from app.security import hash_password

router = APIRouter(prefix="/staff", tags=["staff"])


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin"))],
)
def create_staff_member(payload: UserCreate, db: Session = Depends(get_db)) -> UserRead:
    if db.scalar(select(User).where(User.email == str(payload.email).lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Email уже занят")
    user = User(
        email=str(payload.email).lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserRead.model_validate(user)


@router.get("", response_model=list[UserRead], dependencies=[Depends(require_roles("admin", "manager"))])
def list_staff(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> list[UserRead]:
    rows = db.scalars(select(User).order_by(User.id).offset(skip).limit(limit)).all()
    return [UserRead.model_validate(r) for r in rows]


@router.patch("/{user_id}", response_model=UserRead, dependencies=[Depends(require_roles("admin"))])
def update_staff(user_id: int, payload: UserAdminUpdate, db: Session = Depends(get_db)) -> UserRead:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return UserRead.model_validate(user)
