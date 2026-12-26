# Path: features/items/v1/items.py
"""
Purpose:
    CRUD for the company's item catalog.
"""
import math
import traceback

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.logging_config import logger
from app.models import CatalogItem
from app.models.catalog_item import name_key
from app.schemas.catalog_item import CatalogItemIn, CatalogItemOut
from app.utils.core_response import core_response

DUPLICATE = "An item with this name already exists"


def _out(item: CatalogItem) -> dict:
    return CatalogItemOut.model_validate(item).model_dump(mode="json", by_alias=True)


async def _find(session: AsyncSession, company_id: int, item_id: int) -> CatalogItem | None:
    return await session.scalar(
        select(CatalogItem).where(CatalogItem.id == item_id, CatalogItem.company_id == company_id)
    )


async def _name_taken(session: AsyncSession, company_id: int, key: str, exclude_id: int | None = None) -> bool:
    query = select(CatalogItem.id).where(CatalogItem.company_id == company_id, CatalogItem.name_key == key)
    if exclude_id is not None:
        query = query.where(CatalogItem.id != exclude_id)
    return await session.scalar(query) is not None


async def list_items(session: AsyncSession, company_id: int, q: str | None, page: int, limit: int):
    try:
        filters = [CatalogItem.company_id == company_id]
        if q and q.strip():
            filters.append(CatalogItem.name_key.contains(name_key(q), autoescape=True))
        total = await session.scalar(select(func.count()).select_from(CatalogItem).where(*filters)) or 0
        rows = await session.scalars(
            select(CatalogItem).where(*filters).order_by(CatalogItem.name_key).limit(limit).offset((page - 1) * limit)
        )
        return await core_response(
            status_code=200,
            message="Items found",
            data={
                "items": [_out(r) for r in rows],
                "total": total,
                "totalPages": math.ceil(total / limit),
                "currentPage": page,
            },
        )
    except Exception as e:
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to retrieve items")


async def create_item(session: AsyncSession, company_id: int, payload: CatalogItemIn):
    try:
        key = name_key(payload.name)
        if await _name_taken(session, company_id, key):
            return await core_response(status_code=409, message=DUPLICATE)
        item = CatalogItem(company_id=company_id, name=payload.name, name_key=key, price=payload.price)
        session.add(item)
        await session.commit()
        return await core_response(status_code=201, message="Item created", data=_out(item))
    except IntegrityError:
        await session.rollback()
        return await core_response(status_code=409, message=DUPLICATE)
    except Exception as e:
        await session.rollback()
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to create item")


async def update_item(session: AsyncSession, company_id: int, item_id: int, payload: CatalogItemIn):
    try:
        item = await _find(session, company_id, item_id)
        if item is None:
            return await core_response(status_code=404, message="Item not found")
        key = name_key(payload.name)
        if await _name_taken(session, company_id, key, exclude_id=item_id):
            return await core_response(status_code=409, message=DUPLICATE)
        item.name, item.name_key, item.price = payload.name, key, payload.price
        await session.commit()
        return await core_response(status_code=200, message="Item updated", data=_out(item))
    except IntegrityError:
        await session.rollback()
        return await core_response(status_code=409, message=DUPLICATE)
    except Exception as e:
        await session.rollback()
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to update item")


async def delete_item(session: AsyncSession, company_id: int, item_id: int):
    try:
        item = await _find(session, company_id, item_id)
        if item is None:
            return await core_response(status_code=404, message="Item not found")
        await session.delete(item)
        await session.commit()
        return await core_response(status_code=200, message="Item deleted", data={"id": item_id})
    except Exception as e:
        await session.rollback()
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to delete item")
