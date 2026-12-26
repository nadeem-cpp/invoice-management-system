# Path: features/items/routes.py
"""
Purpose:
    Item catalog routes, scoped to the authenticated company.

What it does:
    - GET    ""            list/search items (q, page, limit up to 1000 so the invoice
                           page can load the whole catalog for instant search)
    - POST   ""            add an item
    - PUT    "/{item_id}"  rename / reprice an item
    - DELETE "/{item_id}"  delete an item
"""
from fastapi import APIRouter, Query

from app.features.items.v1.items import create_item, delete_item, list_items, update_item
from app.schemas.catalog_item import CatalogItemIn
from app.utils.get_curr_user import CurrentCompany, DBSession

router = APIRouter()


@router.get("")
async def read_items(
    company: CurrentCompany,
    session: DBSession,
    q: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=1000),
):
    return await list_items(session, company.id, q, page, limit)


@router.post("")
async def add_item(payload: CatalogItemIn, company: CurrentCompany, session: DBSession):
    return await create_item(session, company.id, payload)


@router.put("/{item_id}")
async def edit_item(item_id: int, payload: CatalogItemIn, company: CurrentCompany, session: DBSession):
    return await update_item(session, company.id, item_id, payload)


@router.delete("/{item_id}")
async def remove_item(item_id: int, company: CurrentCompany, session: DBSession):
    return await delete_item(session, company.id, item_id)
