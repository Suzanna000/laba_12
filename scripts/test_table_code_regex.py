#!/usr/bin/env python3
"""Задание 10: проверка регулярного выражения кода стола (см. app.schemas.TABLE_CODE_RE)."""

from __future__ import annotations

import re

TABLE_CODE_RE = re.compile(r"^[A-Z]{2,4}-\d{3}$")

VALID = ("MN-001", "VIP-001", "ABCD-999", "ZZ-000", "MAIN-123")
INVALID = ("mn-001", "VIP-01", "VIP-0001", "V-001", "VIP_001", "MN001", "")


def main() -> None:
    print("Валидные:")
    for s in VALID:
        ok = bool(TABLE_CODE_RE.match(s))
        print(f"  {s!r} -> {'OK' if ok else 'FAIL'}")
    print("Невалидные (ожидаем отказ):")
    for s in INVALID:
        ok = bool(TABLE_CODE_RE.match(s))
        print(f"  {s!r} -> {'FAIL (ожид.)' if not ok else 'UNEXPECTED OK'}")


if __name__ == "__main__":
    main()
