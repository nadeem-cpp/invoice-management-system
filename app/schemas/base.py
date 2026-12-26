# Path: schemas/base.py
"""
Purpose:
    Shared Pydantic config and types for request/response schemas.

What it does:
    - CamelModel: snake_case in Python, camelCase on the wire (matches the React code).
    - MoneyIn: accepts any finite, non-negative number up to MAX_AMOUNT and rounds it
      half-up to paisa (browsers send float noise such as 0.30000000000000004).
    - MoneyOut: Decimal serialized to JSON as a number.
    - NonBlankStr: trimmed string that must not be empty.
"""
import math
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, PlainSerializer
from pydantic.alias_generators import to_camel

CENT = Decimal("0.01")
# Largest amount accepted anywhere (10 billion PKR). Stored as integer paisa, far below SQLite's int64 limit.
MAX_AMOUNT = Decimal("9999999999.99")


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="ignore",
    )


def parse_money(value) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("must be a number")
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("must be a finite number")
        # repr gives the shortest form the browser meant: 2.675, not 2.67499999...
        value = repr(value)
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError("must be a number")
    if not amount.is_finite():
        raise ValueError("must be a finite number")
    too_large = ValueError(f"must not be more than {MAX_AMOUNT:,}")
    if abs(amount) > MAX_AMOUNT + 1:  # rough check first: quantize fails on huge numbers
        raise too_large
    amount = amount.quantize(CENT, rounding=ROUND_HALF_UP)
    if abs(amount) > MAX_AMOUNT:
        raise too_large
    return amount if amount != 0 else Decimal("0.00")  # no "-0.00"


def _not_blank(value: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise ValueError("must not be empty")
    return value


MoneyIn = Annotated[Decimal, BeforeValidator(parse_money), Field(ge=0)]
MoneyOut = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
NonBlankStr = Annotated[str, Field(max_length=200), AfterValidator(_not_blank)]
