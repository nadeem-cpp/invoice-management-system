# Path: models/catalog_item.py
"""
Purpose:
    ORM model for a company's saved products (the item catalog).

What it does:
    - Stores a name and default price per item, used for quick search and price fill-in
      on the new-invoice page. Invoices copy the name/price, so editing or deleting an
      item never changes existing invoices.
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Money


class CatalogItem(Base):
    __tablename__ = "catalog_item"
    __table_args__ = (UniqueConstraint("company_id", "name_key", name="uq_catalog_item_company_name"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("company.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String)
    # Lower-cased, trimmed name: keeps names unique per company regardless of case.
    name_key: Mapped[str] = mapped_column(String)
    price: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def name_key(name: str) -> str:
    return " ".join(name.split()).casefold()
