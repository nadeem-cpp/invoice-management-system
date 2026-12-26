# Path: db/base.py
"""
Purpose:
    Declarative base and shared column types for the SQLAlchemy models.

What it does:
    - Defines Base, the DeclarativeBase every ORM model inherits from.
    - Defines Money, which stores Decimal amounts as INTEGER minor units (paisa) so
      arithmetic stays exact on SQLite (Prisma used Decimal(10, 2) on Postgres).
"""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Integer
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

CENT = Decimal("0.01")


class Base(DeclarativeBase):
    pass


def to_money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(CENT, rounding=ROUND_HALF_UP)


class Money(TypeDecorator):
    impl = Integer
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return int(to_money(value) * 100)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return (Decimal(value) / 100).quantize(CENT)
