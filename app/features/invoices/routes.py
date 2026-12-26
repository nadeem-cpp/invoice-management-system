# Path: features/invoices/routes.py
"""
Purpose:
    Invoice routes. Every route is scoped to the authenticated company.

What it does:
    - GET  ""             list invoices (page, limit, name filter)
    - POST ""             create an invoice with its products
    - PUT  ""             update the paid amount and paid date
    - GET  "/{invoice_id}" one invoice with products
"""
from fastapi import APIRouter, Query

from app.features.invoices.v1.create_invoice import create_invoice
from app.features.invoices.v1.get_invoice import get_invoice
from app.features.invoices.v1.list_invoices import list_invoices
from app.features.invoices.v1.update_payment import update_payment
from app.schemas.invoice import InvoiceCreate, InvoicePaymentUpdate
from app.utils.get_curr_user import CurrentCompany, DBSession

router = APIRouter()


@router.get("")
async def read_invoices(
    company: CurrentCompany,
    session: DBSession,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    name: str | None = Query(None),
):
    return await list_invoices(session, company.id, page, limit, name)


@router.post("")
async def add_invoice(payload: InvoiceCreate, company: CurrentCompany, session: DBSession):
    return await create_invoice(session, company.id, payload)


@router.put("")
async def edit_payment(payload: InvoicePaymentUpdate, company: CurrentCompany, session: DBSession):
    return await update_payment(session, company.id, payload)


@router.get("/{invoice_id}")
async def read_invoice(invoice_id: int, company: CurrentCompany, session: DBSession):
    return await get_invoice(session, company.id, invoice_id)
