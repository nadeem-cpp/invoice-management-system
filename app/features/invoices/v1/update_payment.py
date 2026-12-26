import traceback

from sqlalchemy.ext.asyncio import AsyncSession

from app.features.invoices.v1.common import find_company_invoice
from app.logging_config import logger
from app.schemas.invoice import InvoicePaymentUpdate
from app.utils.core_response import core_response


async def update_payment(session: AsyncSession, company_id: int, payload: InvoicePaymentUpdate):
    try:
        invoice = await find_company_invoice(session, company_id, payload.id)
        if invoice is None:
            return await core_response(status_code=404, message="Invoice not found")
        if payload.paid_amount > invoice.grand_total:
            return await core_response(status_code=400, message="Paid amount is larger than total amount")

        invoice.paid_amount = payload.paid_amount
        invoice.paid_amount_date = payload.paid_amount_date
        invoice.remaining_amount = invoice.grand_total - payload.paid_amount
        await session.commit()
        return await core_response(status_code=200, message="Invoice updated", data={"id": invoice.id})
    except Exception as e:
        await session.rollback()
        logger.error(f"Error: {e}\n{traceback.format_exc()}")
        return await core_response(status_code=500, message="Failed to update invoice")
