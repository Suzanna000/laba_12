from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# Задание 10: код зоны стола — 2–4 заглавные латинские буквы, дефис, 3 цифры (например VIP-001)
TABLE_CODE_RE = re.compile(r"^[A-Z]{2,4}-\d{3}$")
# SKU блюда: RST + 5 цифр
MENU_SKU_RE = re.compile(r"^RST\d{5}$")


def _validate_table_code(v: str) -> str:
    if not TABLE_CODE_RE.match(v):
        raise ValueError('Код стола: 2–4 заглавные латинские буквы, "-", 3 цифры (пример: VIP-001)')
    return v


def _validate_sku(v: str) -> str:
    if not MENU_SKU_RE.match(v):
        raise ValueError('SKU: префикс RST и 5 цифр (пример: RST00123)')
    return v


# --- Auth & users ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    role: str = Field(default="waiter", pattern=r"^(admin|manager|waiter|kitchen)$")


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: dt.datetime


class UserAdminUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    role: Optional[str] = Field(default=None, pattern=r"^(admin|manager|waiter|kitchen)$")
    is_active: Optional[bool] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# --- Tables ---
class TableBase(BaseModel):
    code: str = Field(min_length=6, max_length=16)
    seats: int = Field(ge=1, le=50)
    zone: str = Field(min_length=1, max_length=64)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def code_fmt(cls, v: str) -> str:
        return _validate_table_code(v.strip())


class TableCreate(TableBase):
    pass


class TableUpdate(BaseModel):
    seats: Optional[int] = Field(default=None, ge=1, le=50)
    zone: Optional[str] = Field(default=None, min_length=1, max_length=64)
    is_active: Optional[bool] = None


class TableRead(TableBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


# --- Menu ---
class MenuItemBase(BaseModel):
    sku: str = Field(min_length=8, max_length=32)
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=4000)
    price: Decimal = Field(ge=Decimal("0"))
    category: str = Field(min_length=1, max_length=80)
    is_available: bool = True
    prep_time_minutes: int = Field(ge=1, le=240)

    @field_validator("sku")
    @classmethod
    def sku_fmt(cls, v: str) -> str:
        return _validate_sku(v.strip().upper())


class MenuItemCreate(MenuItemBase):
    pass


class MenuItemUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=4000)
    price: Optional[Decimal] = Field(default=None, ge=Decimal("0"))
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    is_available: Optional[bool] = None
    prep_time_minutes: Optional[int] = Field(default=None, ge=1, le=240)


class MenuItemRead(MenuItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


# --- Orders ---
class OrderLineCreate(BaseModel):
    menu_item_id: int = Field(ge=1)
    quantity: int = Field(ge=1, le=99)


class OrderLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    menu_item_id: int
    quantity: int
    unit_price: Decimal
    kitchen_status: str


class OrderCreate(BaseModel):
    table_id: int = Field(ge=1)
    notes: Optional[str] = Field(default=None, max_length=2000)


class OrderUpdate(BaseModel):
    status: Optional[str] = Field(
        default=None,
        pattern=r"^(open|sent_to_kitchen|in_progress|ready|served|paid|cancelled)$",
    )
    notes: Optional[str] = Field(default=None, max_length=2000)


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    table_id: int
    waiter_id: int
    status: str
    notes: Optional[str]
    subtotal: Optional[Decimal]
    service_fee: Optional[Decimal]
    total: Optional[Decimal]
    created_at: dt.datetime
    paid_at: Optional[dt.datetime]
    lines: List[OrderLineRead] = Field(default_factory=list)


class OrderLineKitchenUpdate(BaseModel):
    kitchen_status: str = Field(pattern=r"^(pending|queued|cooking|ready|served)$")


class PayOrderResponse(BaseModel):
    order_id: int
    status: str
    subtotal: Decimal
    service_fee: Decimal
    total: Decimal


# --- Analytics ---
class SummaryReport(BaseModel):
    orders_today: int
    revenue_today: Decimal
    open_orders: int
    active_tables: int


class TopMenuRow(BaseModel):
    menu_item_id: int
    name: str
    sku: str
    units_sold: int
    revenue: Decimal
