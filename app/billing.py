"""Расчёт счёта заказа (сервисный сбор зависит от вместимости стола)."""

from __future__ import annotations

from decimal import Decimal
from typing import NamedTuple


class BillBreakdown(NamedTuple):
    subtotal: Decimal
    service_fee: Decimal
    total: Decimal


def compute_bill(subtotal: Decimal, table_seats: int) -> BillBreakdown:
    """
    Сервисный сбор:
    - 8+ мест: 12% от подытога
    - 4–7 мест: 7%
    - меньше 4: без сервиса

    Итог округляется до копеек (2 знака).
    """
    if subtotal < 0:
        raise ValueError("subtotal must be non-negative")
    if table_seats < 1:
        raise ValueError("table_seats must be at least 1")

    if table_seats >= 8:
        rate = Decimal("0.12")
    elif table_seats >= 4:
        rate = Decimal("0.07")
    else:
        rate = Decimal("0")

    service = (subtotal * rate).quantize(Decimal("0.01"))
    total = (subtotal + service).quantize(Decimal("0.01"))
    return BillBreakdown(subtotal=subtotal.quantize(Decimal("0.01")), service_fee=service, total=total)
