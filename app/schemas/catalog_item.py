# Path: schemas/catalog_item.py
from pydantic import Field, field_validator

from app.schemas.base import CamelModel, MoneyIn, MoneyOut


class CatalogItemIn(CamelModel):
    name: str = Field(min_length=1, max_length=200)
    price: MoneyIn = 0

    @field_validator("name")
    @classmethod
    def tidy_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Name cannot be empty")
        return value


class CatalogItemOut(CamelModel):
    id: int
    name: str
    price: MoneyOut
