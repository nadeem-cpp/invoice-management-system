import traceback

from sqlalchemy.ext.asyncio import AsyncSession

from decimal import Decimal

from app.schemas.base import MAX_AMOUNT
from app.logging_config import logger
from app.models import Invoice, Product
from app.schemas.invoice import InvoiceCreate
from app.utils.core_response import core_response


async def create_invoice(session: AsyncSession, company_id: int, payload: InvoiceCreate):
    try:
        # The server is the source of truth for every total. Prices are already
        # rounded to paisa, so each line total is exact: quantity x printed rate.
        products = [
            Product(item=p.item, quantity=p.quantity, price=p.price, total=p.price * p.quantity)
            for p in payload.products
        ]
        current_total = sum((p.total for p in products), Decimal("0"))
        grand_total = current_total + payload.previous_amount
        if grand_total > MAX_AMOUNT:
            return await core_response(status_code=400, message=f"Invoice total must not be more than {MAX_AMOUNT:,}")
        if payload.paid_amount > grand_total:
            return await core_response(status_code=400, message="Paid amount is larger than total amount")

        invoice = Invoice(
            company_id=company_id,
            name=payload.name,
            date=payload.date,
            grand_total=grand_total,
            current_total=current_total,
            previous_amount=payload.previous_amount,
            paid_amount=payload.paid_amount,
            remaining_amount=grand_total - payload.paid_amount,
            products=products,
        )
        if payload.paid_amount_date is not None:
            invoice.paid_amount_date = payload.paid_amount_date

        session.add(invoice)
        await session.commit()
        return await core_response(status_code=201, message="Invoice created", data={"id": invoice.id})
    except Exception as e:
        await session.rollback()
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to create invoice")
