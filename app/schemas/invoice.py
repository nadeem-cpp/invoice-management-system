# Path: schemas/invoice.py
import datetime as dt

from pydantic import Field

from app.schemas.base import CamelModel, MoneyIn, MoneyOut, NonBlankStr

MAX_QUANTITY = 1_000_000
MAX_PRODUCTS = 500


class ProductIn(CamelModel):
    item: str = Field(default="", max_length=500)
    quantity: int = Field(ge=0, le=MAX_QUANTITY)
    price: MoneyIn


class InvoiceCreate(CamelModel):
    """currentTotal, grandTotal and remainingAmount sent by the browser are ignored:
    the server computes them from the products, previous amount and paid amount."""

    name: NonBlankStr
    date: dt.datetime
    previous_amount: MoneyIn = 0
    paid_amount: MoneyIn = 0
    paid_amount_date: dt.datetime | None = None
    products: list[ProductIn] = Field(max_length=MAX_PRODUCTS)


class InvoicePaymentUpdate(CamelModel):
    id: int
    paid_amount: MoneyIn
    paid_amount_date: dt.datetime


class ProductOut(CamelModel):
    id: int
    item: str
    quantity: int
    price: MoneyOut
    total: MoneyOut
    datetime: dt.datetime


class InvoiceSummary(CamelModel):
    id: int
    name: str
    date: dt.datetime
    grand_total: MoneyOut
    paid_amount: MoneyOut
    remaining_amount: MoneyOut
    current_total: MoneyOut
    paid_amount_date: dt.datetime


class InvoiceDetail(InvoiceSummary):
    company_id: int
    previous_amount: MoneyOut
    products: list[ProductOut]
