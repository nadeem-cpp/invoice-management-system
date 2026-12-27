# Path: models/company.py
"""
Purpose:
    ORM model for a company: the account that logs in and owns invoices.
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def default_contacts() -> list[str]:
    # Two empty phone slots, filled in on the setup screen or in Settings.
    return ["", ""]


class Company(Base):
    __tablename__ = "company"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password: Mapped[str] = mapped_column(String)
    contacts: Mapped[list[str]] = mapped_column(JSON, default=default_contacts)
    address: Mapped[str] = mapped_column(String, default="")
    logo: Mapped[str | None] = mapped_column(Text, nullable=True)  # base64 data URL

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    invoices: Mapped[list["Invoice"]] = relationship(  # noqa: F821
        back_populates="company", cascade="all, delete-orphan", passive_deletes=True
    )
