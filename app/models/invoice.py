# Path: models/invoice.py
"""
Purpose:
    ORM models for invoices and their product lines.
"""
import datetime as dt
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Money


def utc_now() -> dt.datetime:
    """Naive UTC timestamp, stored the same way SQLite stores every DateTime here."""
    return dt.datetime.now(dt.UTC).replace(tzinfo=None)


class Invoice(Base):
    __tablename__ = "invoice"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("company.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String, index=True)
    grand_total: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    paid_amount: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    paid_amount_date: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    current_total: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    previous_amount: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    remaining_amount: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    date: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Set on create and on every change (payments). The Excel backup copies only
    # invoices changed since its last run. NULL for rows made before this column existed.
    updated_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=True, index=True
    )

    company: Mapped["Company"] = relationship(back_populates="invoices")  # noqa: F821
    products: Mapped[list["Product"]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Product.id",
    )


class Product(Base):
    __tablename__ = "product"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoice.id", ondelete="CASCADE"), index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    item: Mapped[str] = mapped_column(String)
    price: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    total: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    datetime: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    invoice: Mapped[Invoice] = relationship(back_populates="products")
